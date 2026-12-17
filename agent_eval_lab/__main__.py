"""Command line entrypoint."""
import argparse
import json
from pathlib import Path
import sqlite3
import sys

from .core import ContractError, load_cases, strict_load
from .reporting import compare, markdown
from .runner import run_suite
from .strategies import STRATEGIES

DEFAULT_DATASET = Path("fixtures/scenarios.v1.json")
MAX_DATASET_BYTES = 8 * 1024**2
MAX_REPORT_BYTES = 32 * 1024**2


def _read_utf8(path: Path, limit: int, kind: str) -> str:
    with path.open("rb") as source:
        payload = source.read(limit + 1)
    if len(payload) > limit:
        raise ContractError(f"{kind} exceeds {limit} bytes")
    return payload.decode("utf-8")


def write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def as_json(content: object) -> str:
    return json.dumps(content, indent=2, allow_nan=False, ensure_ascii=False) + "\n"


def main(args=None) -> int:
    parser = argparse.ArgumentParser(description="Offline synthetic agent evaluation")
    subs = parser.add_subparsers(dest="command", required=True)
    run = subs.add_parser("run", help="produce a run report with independently recorded evidence")
    run.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    run.add_argument("--strategy", choices=STRATEGIES, required=True)
    run.add_argument("--output", type=Path, required=True)
    diff = subs.add_parser("compare", help="replay evidence and check candidate for regressions")
    diff.add_argument("baseline", type=Path)
    diff.add_argument("candidate", type=Path)
    diff.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    diff.add_argument("--require-pass", action="append", default=[], metavar="CASE_ID")
    diff.add_argument("--markdown", type=Path)
    diff.add_argument("--json", type=Path)
    options = parser.parse_args(args)
    try:
        cases, fingerprint = load_cases(_read_utf8(options.dataset, MAX_DATASET_BYTES, "dataset"))
        if options.command == "run":
            if options.output.resolve() == options.dataset.resolve():
                raise ContractError("refusing to overwrite dataset")
            report = run_suite(cases, fingerprint, options.strategy)
            write(options.output, as_json(report))
            if any(row["status"] == "invalid" for row in report["cases"]):
                raise ContractError("run has incomplete/invalid evidence")
            return 0
        inputs = {path.resolve() for path in (options.dataset, options.baseline, options.candidate)}
        outputs = [p.resolve() for p in (options.markdown, options.json) if p]
        if len(set(outputs)) != len(outputs) or any(p in inputs for p in outputs):
            raise ContractError("refusing to overwrite inputs or reuse output paths")
        left, right = [
            strict_load(_read_utf8(p, MAX_REPORT_BYTES, "report"))
            for p in (options.baseline, options.candidate)
        ]
        comparison = compare(left, right, cases, fingerprint, required_pass=tuple(options.require_pass))
        result = markdown(comparison)
        if options.markdown:
            write(options.markdown, result)
        if options.json:
            write(options.json, as_json(comparison))
        print(result, end="")
        return int(comparison["gate"] == "regression")
    except (ContractError, OSError, UnicodeError, sqlite3.Error) as exc:
        print(f"invalid: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
