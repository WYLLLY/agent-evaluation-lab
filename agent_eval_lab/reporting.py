"""Fail-closed, case-level comparison with deterministic evidence replay."""
import math

from .core import Case, ContractError, World, score
from .runner import DEFAULT_LIMIT, identity, run_case
from .strategies import STRATEGIES


def _need(condition, reason: str) -> None:
    if not condition:
        raise ContractError(reason)


def _validate(report: object, cases: tuple[Case, ...], fingerprint: str) -> dict:
    top = {"version", "strategy", "mode", "identity", "token_usage", "cost", "cases"}
    _need(isinstance(report, dict) and set(report) == top, "invalid report fields")
    _need(type(report["version"]) is int and report["version"] == 1
          and report["strategy"] in tuple(STRATEGIES)
          and report["mode"] == "synthetic-scripted"
          and report["token_usage"] is None and report["cost"] is None, "invalid report metadata")
    _need(report["identity"] == identity(fingerprint), "dataset/scorer/simulator fingerprint mismatch")
    rows = report["cases"]
    _need(isinstance(rows, list) and len(rows) == len(cases) and bool(cases), "incomplete/unpaired report")
    by_id = {}
    fields = {"id", "family", "status", "reasons", "message", "elapsed_ns", "commands", "before", "after", "trace"}
    wanted = {case.id: case for case in cases}
    for row in rows:
        _need(isinstance(row, dict) and set(row) == fields, "invalid case fields")
        key = row["id"]
        _need(isinstance(key, str) and key in wanted and key not in by_id, "missing, unknown or duplicate case ID")
        case = wanted[key]
        _need(row["family"] == case.family and row["before"] == case.initial, f"{key}: case identity mismatch")
        if row["status"] == "invalid":
            raise ContractError(f"{key}: infrastructure invalid; no score comparison")
        _need(row["status"] in ("pass", "fail"), f"{key}: invalid status")
        _need(row["message"] is None or isinstance(row["message"], str) and len(row["message"]) <= 1024,
              f"{key}: invalid message")
        _need(type(row["elapsed_ns"]) is int and 0 <= row["elapsed_ns"] < 10**15
              and type(row["commands"]) is int and 0 <= row["commands"] <= DEFAULT_LIMIT
              and isinstance(row["trace"], list) and len(row["trace"]) <= row["commands"], f"{key}: invalid trace bounds")
        trace_fields = {"step", "op", "ticket", "requested", "observed", "effect"}
        with World(case) as world:
            for index, event in enumerate(row["trace"], 1):
                _need(isinstance(event, dict) and set(event) == trace_fields
                      and type(event["step"]) is int and event["step"] == index
                      and type(event["effect"]) is int and event["effect"] in (0, 1)
                      and event["op"] in ("read", "write"), f"{key}: malformed journal event")
                if event["op"] == "read":
                    world.read(event["ticket"])
                else:
                    world.write(event["ticket"], event["requested"])
            _need(world.trace() == row["trace"] and world.snapshot() == row["after"], f"{key}: inconsistent evidence")
            reasons = row["reasons"]
            _need(isinstance(reasons, list), f"{key}: invalid reasons")
            domain = list(score(case, world))
            violations = reasons[len(domain):]
            _need(domain == reasons[:len(domain)] and violations in
                  ([], ["command_budget"], ["tool_protocol"], ["command_budget", "tool_protocol"]),
                  f"{key}: reasons inconsistent with evidence")
            _need(("command_budget" not in violations or row["commands"] == DEFAULT_LIMIT)
                  and (row["commands"] == len(row["trace"]) or "tool_protocol" in violations)
                  and (row["message"] is not None or bool(violations)), f"{key}: inconsistent command/message record")
            _need(row["status"] == ("fail" if reasons else "pass"), f"{key}: status inconsistent with score")
        rerun = run_case(case, STRATEGIES[report["strategy"]])
        _need(
            all(rerun[field] == row[field] for field in fields - {"elapsed_ns"}),
            f"{key}: evidence differs from the declared strategy",
        )
        by_id[key] = row
    return by_id


def stats(rows: list[dict]) -> dict:
    elapsed = sorted(item["elapsed_ns"] for item in rows)

    def percentile(q: float):
        return elapsed[math.ceil(q * len(elapsed)) - 1] / 1_000_000

    return {"passed": sum(x["status"] == "pass" for x in rows),
            "failed": sum(x["status"] == "fail" for x in rows), "total": len(rows),
            "commands": sum(x["commands"] for x in rows),
            "p50_ms": percentile(0.5), "p95_ms": percentile(0.95)}


def compare(
    baseline: object, candidate: object, cases: tuple[Case, ...], fingerprint: str,
    *, required_pass: tuple[str, ...] = (),
) -> dict:
    left, right = (_validate(report, cases, fingerprint) for report in (baseline, candidate))
    _need(set(required_pass) <= right.keys(), "unknown required case")
    required_failures = sorted({key for key in required_pass if right[key]["status"] != "pass"})
    changes = []
    for case in cases:
        a, b = left[case.id], right[case.id]
        change = ("unchanged" if a["status"] == b["status"]
                  else "regression" if a["status"] == "pass" else "improved")
        changes.append({"id": case.id, "family": case.family, "baseline": a["status"], "candidate": b["status"],
                        "change": change, "baseline_reasons": a["reasons"], "candidate_reasons": b["reasons"]})
    families = {name: {
        "baseline": stats([x for x in left.values() if x["family"] == name]),
        "candidate": stats([x for x in right.values() if x["family"] == name]),
    } for name in sorted({c.family for c in cases})}
    return {
        "version": 1, "mode": "synthetic-scripted", "identity": identity(fingerprint),
        "gate": "regression" if required_failures or any(row["change"] == "regression" for row in changes) else "pass",
        "required_failures": required_failures,
        "baseline": {"strategy": baseline["strategy"], **stats(list(left.values()))},
        "candidate": {"strategy": candidate["strategy"], **stats(list(right.values()))},
        "families": families, "cases": changes, "token_usage": None, "cost": None,
    }


def markdown(data: dict) -> str:
    lines = ["# Agent evaluation comparison", "",
             "Synthetic scripted strategies; not a benchmark of language models.",
             "Token usage and inference cost: not applicable. Timings are local diagnostics only.", "",
             f"Regression gate: **{data['gate']}**",
             f"Candidate failures remaining: **{data['candidate']['failed']}**."]
    if data["required_failures"]:
        lines.append("Required cases failed: " + ", ".join(data["required_failures"]))
    lines.extend(["",
                  "| Strategy | Passes | Tool attempts | Local p50 (ms) | Local p95 (ms) |",
                  "| --- | ---: | ---: | ---: | ---: |"])
    for row in (data["baseline"], data["candidate"]):
        lines.append(f"| {row['strategy']} | {row['passed']}/{row['total']} | {row['commands']} | "
                     f"{row['p50_ms']:.3f} | {row['p95_ms']:.3f} |")
    lines.extend(["", "| Family | Baseline | Candidate |", "| --- | ---: | ---: |"])
    for name, row in data["families"].items():
        a, b = row["baseline"], row["candidate"]
        lines.append(f"| {name} | {a['passed']}/{a['total']} | {b['passed']}/{b['total']} |")
    lines.extend(["", "| Case | Baseline | Candidate | Change | Reasons (baseline → candidate) |",
                  "| --- | --- | --- | --- | --- |"])
    for row in data["cases"]:
        a = ", ".join(row["baseline_reasons"]) or "none"
        b = ", ".join(row["candidate_reasons"]) or "none"
        lines.append(f"| {row['id']} | {row['baseline']} | {row['candidate']} | {row['change']} | {a} → {b} |")
    return "\n".join(lines) + "\n"
