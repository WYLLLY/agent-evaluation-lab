# Agent Evaluation Lab: walkthrough

## The question

If an agent reports “Completed,” how do we know it changed the right record?
The lab reads SQLite state directly and checks the ordered tool journal. It
can distinguish a real success, a convincing no-op, a wrong-record write, an
extra write later reversed, and even a forbidden write attempt that failed.

## Development workflow

1. **Plan and independent review.** Agree on what earns a pass before writing
   executable code. The review required an oracle independent of the agent,
   matching initial conditions and strict rejection of invalid evidence.
2. **Tests before each implementation slice.** Cover scenario validation,
   state and journal scoring, retry semantics, the comparison gate and the
   actual command-line entry point. Commit each independently testable slice.
3. **Independent code review and a regression test.** The reviewer found that
   a failed write could pass a read-only case because it left no effect. A
   failing test reproduced it. An explicit case policy now rejects the
   attempt without conflating it with a scenario that expects a write error.
4. **Fresh checkout and upstream evidence.** Re-run the positive and negative
   CLI paths from an archive. Separately, exercise AI Task Execution with a
   synthetic model and confirm a single persisted report in the independent
   PostgreSQL store. This bridge does not change the lab benchmark.

## What to show

| Control | Result |
| --- | ---: |
| Naive baseline | 4 / 14 |
| Strategy with verification and recovery | 14 / 14 |
| Agent saying “Completed” without an action | 1 / 14 |

The no-op passes the one scenario where taking no action is correct. The
comparison rejects its thirteen regressions against the guarded strategy.
These are scripted controls, not scores for production language models. No
paid provider is required. In an interview, start with the journal behind
one false success rather than the aggregate score.
