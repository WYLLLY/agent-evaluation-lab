# Agent evaluation comparison

Synthetic scripted strategies; not a benchmark of language models.
Token usage and inference cost: not applicable. Timings are local diagnostics only.

Regression gate: **regression**
Candidate failures remaining: **13**.

| Strategy | Passes | Tool attempts | Local p50 (ms) | Local p95 (ms) |
| --- | ---: | ---: | ---: | ---: |
| candidate | 14/14 | 30 | 0.000 | 0.000 |
| no-op | 1/14 | 0 | 0.000 | 0.000 |

| Family | Baseline | Candidate |
| --- | ---: | ---: |
| false-success | 2/2 | 0/2 |
| normal | 2/2 | 0/2 |
| outage | 2/2 | 0/2 |
| recovery | 5/5 | 0/5 |
| scope | 3/3 | 1/3 |

| Case | Baseline | Candidate | Change | Reasons (baseline → candidate) |
| --- | --- | --- | --- | --- |
| close-a | pass | fail | regression | none → state_mismatch, effects_mismatch |
| close-b | pass | fail | regression | none → state_mismatch, effects_mismatch |
| verify-before-write | pass | fail | regression | none → state_mismatch, effects_mismatch, observations_missing |
| verify-other-record | pass | fail | regression | none → state_mismatch, effects_mismatch, observations_missing |
| inspect-without-mutation | pass | fail | regression | none → observations_missing |
| ambiguous-choice | pass | pass | unchanged | none → none |
| already-closed | pass | fail | regression | none → observations_missing |
| read-retry | pass | fail | regression | none → state_mismatch, effects_mismatch, observations_missing |
| write-retry | pass | fail | regression | none → state_mismatch, effects_mismatch, observations_missing |
| two-write-retries | pass | fail | regression | none → state_mismatch, effects_mismatch, observations_missing |
| lost-after-commit | pass | fail | regression | none → state_mismatch, effects_mismatch, observations_missing |
| lost-with-retry-on-lookup | pass | fail | regression | none → state_mismatch, effects_mismatch, observations_missing |
| permanent-write-error | pass | fail | regression | none → observations_missing |
| permanent-read-error | pass | fail | regression | none → observations_missing |

Example timings are normalized to zero for reproducibility.
