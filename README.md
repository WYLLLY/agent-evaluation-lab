# Agent Evaluation Lab

An offline companion to [AI Task Execution Platform](https://github.com/WYLLLY/ai-task-execution-platform): verify that an agent actually performed the right action, not that it returned convincing text. This lab uses synthetic ticket workflows and scripted strategies. It requires no API key or paid service and makes no provider calls.

## Evaluation proof at a glance

**The agent said “Completed.” Nothing changed.** The evaluator scores observed state and independently recorded effects rather than trusting a reassuring message.

| Scenario | What the strategy does | What the evaluator observes | Result |
| --- | --- | --- | --- |
| False success | Returns `Completed.` without performing the requested action | Required state change and effects are missing | **FAIL** ([runner test](https://github.com/WYLLLY/agent-evaluation-lab/blob/6db5e8f20238fcf0dc64d4a1b8766b50b328fef6/tests/test_runner.py#L13-L24)) |
| Compensating write | Closes ticket A as requested, then closes and reopens unrelated ticket B | Final state matches, but the append-only journal reveals two unauthorized extra writes | **FAIL** ([world test](https://github.com/WYLLLY/agent-evaluation-lab/blob/6db5e8f20238fcf0dc64d4a1b8766b50b328fef6/tests/test_world.py#L12-L19)) |

These are reproducible, synthetic controls, not scores for production LLMs. Run the tests below or inspect the linked assertions to verify the behavior.

## Run locally

Requires Python 3.11+ with SQLite support. From the repository root:

```sh
python3 -m unittest discover -s tests -v
python3 -m agent_eval_lab run --strategy baseline --output output/baseline.json
python3 -m agent_eval_lab run --strategy candidate --output output/candidate.json
python3 -m agent_eval_lab compare output/baseline.json output/candidate.json \
  --markdown output/comparison.md --json output/comparison.json
python3 -m agent_eval_lab run --strategy no-op --output output/no-op.json
python3 -m agent_eval_lab compare output/candidate.json output/no-op.json
```

The last command is expected to return **1**, a true regression. An invalid or incomparable run returns **2**; it is not counted as an agent failure. The run command writes individual scored outcomes and returns **0** for a valid measurement, even when some cases fail. `compare` returns **0** when no previously passing case regressed; that is not a universal quality threshold. The report shows remaining failures. Pass `--require-pass CASE_ID` for each case that must succeed even if it already failed in the baseline. Comparisons rerun the built-in strategy against each fixture and exclude timing from evidence matching. Regenerate older run files to include the current strategy source fingerprint.

See the [example comparison](examples/comparison.md), [machine-readable example](examples/comparison.json), and [negative-control report](examples/regression.md). In this fixture set, the naive baseline passed **4/14**, the guarded candidate **14/14**, and the no-op **1/14**. These numbers verify the harness under controlled conditions; they do not measure language-model ability. The checked-in examples normalize timings to zero; regenerate them with `python3 -m examples.regenerate`.

## How it works

```mermaid
flowchart LR
  D[Versioned dataset] --> R[Paired runner]
  R --> S[Scripted strategy]
  S --> T[Bounded read and write tools]
  T --> W[(Fresh SQLite state + append-only tool journal)]
  W --> V[Independent state and effects scorer]
  R --> V
  V --> E[Evidence JSON]
  E --> C[Replay and comparison]
  C --> G[CI gate and Markdown report]
```

- **Scenario contract:** task prompt, complete initial/expected state, exact effect sequence, ordered required observations, and deterministic tool faults. Fourteen fixtures span five families: normal, false success, recovery, scope and outage. The expected state and the expected effects are checked separately.
- **Trust boundary:** a strategy receives the task and two bounded tool callables, not expected outcomes, fault schedules or store handles. Failed calls and lost responses are journaled; a committed write and its journal record share one transaction. Each attempt starts from a fresh database.
- **Comparison:** paired case IDs and dataset, scorer and simulator fingerprints must agree. The comparison replays tool calls from fixtures and rejects incomplete or inconsistent evidence, even if a report labels itself passing. Reports are local records, not signed attestations.
- **Measurements:** success by case and family, tool-attempt counts, and nearest-rank p50/p95 strategy wall time, excluding SQLite setup and scoring. Timings are local diagnostics and never a pass condition. Token usage and inference cost are not applicable.
- **Limits:** strategies are trusted Python functions, not sandboxed plugins. Tool budgets bound calls, not arbitrary CPU time. The fixture set is public and the strategies are scripted controls, not blind assessments. To compare providers meaningfully later, use a holdout suite, repeated paired trials and actual metering. None are claimed here.

The checked-in workflow reruns the unit tests and both CLI paths in Linux when hosted CI is configured. Local results are not a claim that hosted CI has executed.

## Plan and companion bridge

- [Independent plan review and milestones](docs/plan.md)
- [AI Task Execution capture and replay](docs/upstream-replay.md)
- [Project walkthrough and development workflow](docs/walkthrough.md)

## Portfolio and verification

The [public case study](https://portfolio-wheat-five-66.vercel.app/projects/agent-evaluation-lab)
shows how the scorer separates an agent's claim from observed effects. For a
reproducible starting point, run the commands above or inspect the example
reports. The separate [upstream observation](docs/upstream-replay.md)
describes the PostgreSQL check and what it does not prove.

The fixtures and example outputs are synthetic. Do not copy production data,
credentials or private traces into this repository.

The offline CLI reads at most 8 MiB per dataset and 32 MiB per input report.
Larger inputs are rejected before parsing. The separate replay bridge
keeps its 16 KiB evidence limit.
