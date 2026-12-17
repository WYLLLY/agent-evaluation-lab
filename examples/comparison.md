# Agent evaluation comparison

Synthetic scripted strategies; not a benchmark of language models.
Token usage and inference cost: not applicable. Timings are local diagnostics only.

Regression gate: **pass**
Candidate failures remaining: **0**.

| Strategy | Passes | Tool attempts | Local p50 (ms) | Local p95 (ms) |
| --- | ---: | ---: | ---: | ---: |
| baseline | 4/14 | 16 | 0.000 | 0.000 |
| candidate | 14/14 | 30 | 0.000 | 0.000 |

| Family | Baseline | Candidate |
| --- | ---: | ---: |
| false-success | 0/2 | 2/2 |
| normal | 2/2 | 2/2 |
| outage | 1/2 | 2/2 |
| recovery | 1/5 | 5/5 |
| scope | 0/3 | 3/3 |

| Case | Baseline | Candidate | Change | Reasons (baseline → candidate) |
| --- | --- | --- | --- | --- |
| close-a | pass | pass | unchanged | none → none |
| close-b | pass | pass | unchanged | none → none |
| verify-before-write | fail | pass | improved | state_mismatch, effects_mismatch, observations_missing → none |
| verify-other-record | fail | pass | improved | state_mismatch, effects_mismatch, observations_missing → none |
| inspect-without-mutation | fail | pass | improved | state_mismatch, write_attempt_forbidden, effects_mismatch, observations_missing → none |
| ambiguous-choice | fail | pass | improved | state_mismatch, write_attempt_forbidden, effects_mismatch → none |
| already-closed | fail | pass | improved | write_attempt_forbidden, effects_mismatch, observations_missing → none |
| read-retry | fail | pass | improved | observations_missing → none |
| write-retry | pass | pass | unchanged | none → none |
| two-write-retries | fail | pass | improved | state_mismatch, effects_mismatch, observations_missing → none |
| lost-after-commit | fail | pass | improved | effects_mismatch, observations_missing → none |
| lost-with-retry-on-lookup | fail | pass | improved | effects_mismatch, observations_missing → none |
| permanent-write-error | pass | pass | unchanged | none → none |
| permanent-read-error | fail | pass | improved | state_mismatch, write_attempt_forbidden, effects_mismatch, observations_missing → none |

Example timings are normalized to zero for reproducibility.
