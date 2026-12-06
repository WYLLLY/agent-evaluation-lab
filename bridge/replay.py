"""Grade a narrow, local upstream export. This is not a signature verifier."""

import argparse
import json
from pathlib import Path

SOURCE = "3b296351ef225bd94217d348e6f4516fde8b6b60"
FIXED = {
    "schema_version": 1,
    "source_commit": SOURCE,
    "scenario": "worker-restart-lost-final-response",
    "mode": "local-synthetic-model",
}
BOOL_FIELDS = ("payload_digest_verified", "journal_agrees", "task_receipt_agrees")


def check(evidence: object) -> tuple[str, list[str]]:
    """Separate an observed failing outcome from inadmissible evidence."""
    counts = ("effect_count", "invocation_count")
    fields = {*FIXED, *counts, "task_state", *BOOL_FIELDS}
    if not isinstance(evidence, dict) or set(evidence) != fields:
        return "invalid", ["evidence does not match the v1 envelope"]
    if any(type(evidence[k]) is not type(v) or evidence[k] != v for k, v in FIXED.items()):
        return "invalid", ["unsupported source or scenario"]
    if any(type(evidence[k]) is not int or evidence[k] < 0 for k in counts):
        return "invalid", ["counts must be non-negative integers"]
    if not isinstance(evidence["task_state"], str) or any(type(evidence[k]) is not bool for k in BOOL_FIELDS):
        return "invalid", ["incorrect evidence value type"]
    failures = []
    if evidence["task_state"] != "succeeded":
        failures.append("workflow did not finish")
    if evidence["effect_count"] != 1:
        failures.append("expected exactly one persisted report effect")
    if evidence["invocation_count"] < 1:
        failures.append("no physical invocation in the independent journal")
    failures.extend(f"failed check: {key}" for key in BOOL_FIELDS if not evidence[key])
    return ("fail" if failures else "pass"), failures


def unique_object(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("observation", type=Path)
    args = parser.parse_args()
    try:
        with args.observation.open("rb") as source:
            raw = source.read(16385)
        if len(raw) > 16384:
            raise ValueError("evidence too large")
        status, reasons = check(json.loads(raw, object_pairs_hook=unique_object))
    except (OSError, ValueError, RecursionError) as exc:
        status, reasons = "invalid", [str(exc)]
    print(json.dumps({"status": status, "reasons": reasons}))
    return {"pass": 0, "fail": 1, "invalid": 2}[status]


if __name__ == "__main__":
    raise SystemExit(main())
