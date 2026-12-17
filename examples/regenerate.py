"""Regenerate the checked-in scripted evidence examples from the current source."""
from pathlib import Path

from agent_eval_lab.__main__ import as_json
from agent_eval_lab.core import load_cases
from agent_eval_lab.reporting import compare, markdown
from agent_eval_lab.runner import run_suite

EXAMPLES = Path(__file__).resolve().parent
TIMING_NOTE = "\nExample timings are normalized to zero for reproducibility.\n"


def render_examples() -> dict[str, str]:
    dataset = EXAMPLES.parent / "fixtures/scenarios.v1.json"
    cases, fingerprint = load_cases(dataset.read_text(encoding="utf-8"))
    baseline, candidate, noop = (
        run_suite(cases, fingerprint, strategy) for strategy in ("baseline", "candidate", "no-op")
    )
    for report in (baseline, candidate, noop):
        for row in report["cases"]:
            row["elapsed_ns"] = 0

    comparison = compare(baseline, candidate, cases, fingerprint)
    regression = compare(candidate, noop, cases, fingerprint)
    return {
        "comparison.json": as_json(comparison),
        "comparison.md": markdown(comparison) + TIMING_NOTE,
        "regression.md": markdown(regression) + TIMING_NOTE,
    }


if __name__ == "__main__":
    for name, content in render_examples().items():
        (EXAMPLES / name).write_text(content, encoding="utf-8")
