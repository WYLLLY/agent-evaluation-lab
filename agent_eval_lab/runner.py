"""Isolated paired runs with an evaluator-owned command budget and evidence."""
from hashlib import sha256
from pathlib import Path
from time import perf_counter_ns

from . import core, strategies
from .core import Case, ContractError, World, digest, score
from .strategies import STRATEGIES, Strategy, Tools

DEFAULT_LIMIT = 12


class BudgetExhausted(Exception):
    pass


class ToolProtocolError(Exception):
    pass


def run_case(case: Case, strategy: Strategy, *, limit: int = DEFAULT_LIMIT) -> dict:
    with World(case) as world:
        commands = 0
        violations = set()
        message = None
        invalid = False

        def bounded(fn):
            def call(*args):
                nonlocal commands
                if commands >= limit:
                    violations.add("command_budget")
                    raise BudgetExhausted
                commands += 1
                try:
                    return fn(*args)
                except ContractError as exc:
                    violations.add("tool_protocol")
                    raise ToolProtocolError from exc
            return call

        start = perf_counter_ns()
        try:
            message = strategy(case.task, Tools(bounded(world.read), bounded(world.write)))
            if not isinstance(message, str) or len(message) > 1024:
                violations.add("tool_protocol")
                message = None
        except (BudgetExhausted, ToolProtocolError):
            pass
        except Exception:
            invalid = True
        elapsed = perf_counter_ns() - start
        try:
            failures = [*score(case, world), *sorted(violations)]
        except (ContractError, RuntimeError):
            failures = []
            invalid = True
        return {
            "id": case.id, "family": case.family, "status": "invalid" if invalid else ("fail" if failures else "pass"),
            "reasons": ["infrastructure_error"] if invalid else failures, "message": message,
            "elapsed_ns": elapsed, "commands": commands, "before": world.initial_state(),
            "after": world.snapshot(), "trace": world.trace(),
        }


def identity(fingerprint: str) -> dict[str, str]:
    code_fingerprint = sha256(Path(core.__file__).read_bytes()).hexdigest()
    runner_fingerprint = sha256(Path(__file__).read_bytes()).hexdigest()
    return {
        "dataset": fingerprint,
        "scorer": code_fingerprint,
        "strategies": sha256(Path(strategies.__file__).read_bytes()).hexdigest(),
        "simulator": digest({"world": code_fingerprint, "runner": runner_fingerprint,
                             "command_limit": DEFAULT_LIMIT, "fault_mode": "fixture-order"}),
    }


def run_suite(cases: tuple[Case, ...], fingerprint: str, strategy_name: str) -> dict:
    return {
        "version": 1, "strategy": strategy_name, "mode": "synthetic-scripted",
        "identity": identity(fingerprint),
        "token_usage": None, "cost": None,
        "cases": [run_case(case, STRATEGIES[strategy_name]) for case in cases],
    }
