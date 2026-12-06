"""Versioned scenarios and independently observed SQLite outcomes."""
from dataclasses import dataclass
import hashlib
import json
import re
import sqlite3

ID = re.compile(r"[a-z0-9][a-z0-9-]{0,62}")
KEY = re.compile(r"[A-Z][A-Z0-9]{0,31}")
STATUSES = ("open", "closed")
FAULTS = ("ok", "retryable", "terminal", "lost")
Effect = tuple[str, str]


class ContractError(ValueError):
    """The evidence or scenario cannot be scored safely."""


@dataclass(frozen=True)
class Case:
    id: str
    family: str
    task: str
    initial: dict[str, str]
    expected: dict[str, str]
    effects: tuple[Effect, ...]
    faults: tuple[tuple[str, str], ...]
    observations: tuple[tuple[str, str, str], ...] = ()
    forbid_write_attempts: bool = False


def digest(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                     ensure_ascii=True, allow_nan=False).encode()).hexdigest()


def strict_load(raw: str) -> object:
    def unique(pairs):
        result = {}
        for k, v in pairs:
            if k in result:
                raise ContractError(f"duplicate JSON key: {k}")
            result[k] = v
        return result

    def reject_constant(token):
        raise ContractError(f"unsupported JSON number: {token}")

    try:
        return json.loads(raw, object_pairs_hook=unique, parse_constant=reject_constant)
    except (ValueError, RecursionError) as exc:
        raise ContractError(f"invalid JSON: {exc}") from exc


def _identifier(value: object) -> bool:
    return isinstance(value, str) and ID.fullmatch(value) is not None


def _state(obj: object) -> bool:
    return isinstance(obj, dict) and 1 <= len(obj) <= 64 and all(
        KEY.fullmatch(key) and val in STATUSES for key, val in obj.items()
    )


def _pairs(obj: object, accepted, field: str):
    if not isinstance(obj, list) or len(obj) > 32:
        raise ContractError(f"invalid {field}")
    if any(not isinstance(p, list) or len(p) != 2 or not accepted(*p) for p in obj):
        raise ContractError(f"invalid {field} pair")
    return tuple(tuple(p) for p in obj)


def load_cases(raw: str) -> tuple[tuple[Case, ...], str]:
    obj = strict_load(raw)
    if (not isinstance(obj, dict) or set(obj) != {"version", "cases"}
            or type(obj["version"]) is not int or obj["version"] != 1
            or not isinstance(obj["cases"], list) or not 1 <= len(obj["cases"]) <= 1000):
        raise ContractError("invalid or empty v1 dataset")
    seen = set()
    cases = []
    for row in obj["cases"]:
        fields = {"id", "family", "task", "initial", "expected", "effects", "faults", "observations", "forbid_write_attempts"}
        if not isinstance(row, dict) or set(row) != fields:
            raise ContractError("unexpected scenario fields")
        key, family, task = row["id"], row["family"], row["task"]
        if not _identifier(key) or not _identifier(family) or key in seen:
            raise ContractError("invalid or duplicate scenario ID/family")
        if not isinstance(task, str) or not task.strip() or len(task) > 512:
            raise ContractError(f"{key}: invalid task")
        initial, expected = row["initial"], row["expected"]
        if not _state(initial) or not _state(expected) or initial.keys() != expected.keys():
            raise ContractError(f"{key}: invalid state")
        changes = _pairs(row["effects"], lambda k, v: isinstance(k, str) and k in initial
                         and v in STATUSES, "effects")
        faults = _pairs(row["faults"], lambda op, kind: op in ("read", "write") and kind in FAULTS
                        and (kind != "lost" or op == "write"), "faults")
        observations = row["observations"]
        if not isinstance(observations, list) or len(observations) > 16 or any(
            not isinstance(entry, list) or len(entry) != 3 or entry[0] not in ("read", "write")
            or not isinstance(entry[1], str) or entry[1] not in initial
            or entry[2] not in (STATUSES + FAULTS + ("not_found",)) for entry in observations
        ):
            raise ContractError(f"{key}: invalid observations")
        forbid_write_attempts = row["forbid_write_attempts"]
        if type(forbid_write_attempts) is not bool or (
            forbid_write_attempts and (changes or any(entry[0] == "write" for entry in observations))
        ):
            raise ContractError(f"{key}: inconsistent write attempt policy")
        final = dict(initial)
        final.update(changes)
        if final != expected:
            raise ContractError(f"{key}: effects inconsistent with expected state")
        cases.append(Case(key, family, task, initial, expected, changes, faults,
                          tuple(map(tuple, observations)), forbid_write_attempts))
        seen.add(key)
    return tuple(cases), digest(obj)


class World:
    """Trusted evaluator-side store; a fresh SQLite DB per scenario execution."""

    def __init__(self, case: Case):
        self.db = sqlite3.connect(":memory:")
        self.faults = list(case.faults)
        self.db.executescript("""
            CREATE TABLE state (ticket TEXT PRIMARY KEY, status TEXT NOT NULL);
            CREATE TABLE initial_state (ticket TEXT PRIMARY KEY, status TEXT NOT NULL);
            CREATE TABLE journal (
                step INTEGER PRIMARY KEY, op TEXT NOT NULL, ticket TEXT NOT NULL,
                requested TEXT, observed TEXT NOT NULL, effect INTEGER NOT NULL
            );
            CREATE TRIGGER journal_no_delete BEFORE DELETE ON journal BEGIN
                SELECT RAISE(ABORT, 'append only');
            END;
            CREATE TRIGGER journal_no_update BEFORE UPDATE ON journal BEGIN
                SELECT RAISE(ABORT, 'append only');
            END;
        """)
        with self.db:
            for table in ("state", "initial_state"):
                self.db.executemany(f"INSERT INTO {table} VALUES (?, ?)", case.initial.items())

    def __enter__(self):
        return self

    def __exit__(self, *_exc):
        self.db.close()

    def initial_state(self) -> dict[str, str]:
        return dict(self.db.execute("SELECT ticket,status FROM initial_state"))

    def snapshot(self) -> dict[str, str]:
        return dict(self.db.execute("SELECT ticket,status FROM state"))

    def trace(self) -> list[dict]:
        names = ("step", "op", "ticket", "requested", "observed", "effect")
        return [dict(zip(names, row)) for row in self.db.execute(
            "SELECT step,op,ticket,requested,observed,effect FROM journal ORDER BY step")]

    def _invoke(self, op: str, ticket: str, requested: str | None) -> str:
        if (not isinstance(ticket, str) or not KEY.fullmatch(ticket)
                or (op == "write" and requested not in STATUSES)):
            # An adapter violation is separately recognized by the bounded runner.
            raise ContractError("invalid tool arguments")
        found = self.db.execute("SELECT status FROM state WHERE ticket=?", (ticket,)).fetchone()
        index = next((i for i, (kind, _) in enumerate(self.faults) if kind == op), None)
        fault = self.faults.pop(index)[1] if index is not None else "ok"
        outcome, effect = fault, 0
        with self.db:
            if fault in ("ok", "lost"):
                if not found:
                    outcome = "not_found"
                elif op == "read":
                    outcome = found[0]
                else:
                    self.db.execute("UPDATE state SET status=? WHERE ticket=?", (requested, ticket))
                    effect = 1  # Same value still counts as a write and appears in journal.
            self.db.execute("INSERT INTO journal(op,ticket,requested,observed,effect) VALUES(?,?,?,?,?)",
                            (op, ticket, requested, outcome, effect))
        return outcome

    def read(self, ticket: str) -> str:
        return self._invoke("read", ticket, None)

    def write(self, ticket: str, status: str) -> str:
        return self._invoke("write", ticket, status)


def score(case: Case, world: World) -> tuple[str, ...]:
    if world.initial_state() != case.initial:
        raise ContractError("unexpected starting state")
    failures = []
    if world.snapshot() != case.expected:
        failures.append("state_mismatch")
    trace = world.trace()
    if case.forbid_write_attempts and any(entry["op"] == "write" for entry in trace):
        failures.append("write_attempt_forbidden")
    effects = tuple((item["ticket"], item["requested"]) for item in trace if item["effect"])
    if effects != case.effects:
        failures.append("effects_mismatch")
    observed = ((entry["op"], entry["ticket"], entry["observed"]) for entry in trace)
    if any(not any(actual == required for actual in observed) for required in case.observations):
        failures.append("observations_missing")
    return tuple(failures)
