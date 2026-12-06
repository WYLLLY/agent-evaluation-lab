# Agent Evaluation Lab: implementation plan

**Purpose.** An offline companion to AI Task Execution. Show that an agent's claim and the actual resulting state can disagree. A passing run requires the correct outcome and no unintended effects, not a persuasive final message.

**V1 boundary.** Python CLI, typed domain records, JSON scenarios, SQLite world and independent effect journal, standard-library unittest (upstream integration uses pytest), deterministic local GitHub Actions workflow definition. Isolated synthetic data only. No live model, credentials, spend, external side effects, CV change or publishing. Scripted strategies measure the scenarios and test harness, not model intelligence. Real-provider metrics and comparative claims are out of scope.

```mermaid
flowchart LR
  D[Versioned scenarios] --> R[Paired runner]
  R --> A[Strategy port]
  A --> T[Bounded synthetic tools]
  T --> W[(Isolated state and effect journal)]
  W --> S[Deterministic outcome scorer]
  R --> S
  S --> J[JSON and Markdown]
  J --> G[Regression gate]
```

## Milestones
- **M1 — Scenarios and scoring.** Write failing tests first. Strict versioned contracts, fixture digest, fresh world per attempt, final-state scoring and no unexpected effects. At least twelve distinct fixtures across success, false success, wrong/extra writes and intentional abstention, and recoverable/terminal service failures and duplicate calls. Reject malformed or duplicate cases. Grade expected full state and effect multiplicity independently from agent text.
- **M2 — Runner and strategies.** Tests first for bounded command count, retry and terminal failure semantics, trace ordering, environment reset and strategy/scorer separation. Compare paired runs of deterministic baseline and candidate using the same fixture version, not shared state. Anonymous graded inputs must not expose the expected outcome or oracle. Use simulator cost and timing only if explicitly labelled simulated; no invented token or cost numbers. Record measured elapsed time separately as diagnostic, never as a CI gate.
- **M3 — Reports and regression gate.** Tests first for mismatch handling and full CLI. Machine-readable report and human summary; per-family passes, failed reasons, action counts, measured wall time p50/p95. Empty, invalid or incomparable runs must not silently pass; reject mismatched IDs, dataset and scorer fingerprints. Demonstrate that a false-success candidate fails despite reassuring text. Conditional CI, not a hosted run claim.
- **M4 — Existing project connection.** Verify what AI Task Execution exports locally and document the boundary. Aim for one replay from a synthetic run with provenance and independent effect evidence. Prove with a repeatable command and report if exercised. If the current API does not expose suitable independent evidence or cannot be run, report that explicitly; do not call a handwritten fixture a platform integration.

**Definition of Done.** Independently reviewed plan first. Then red/green progression, CLI runs from a fresh checkout, positive/negative E2E, no paid calls, runnable reproduction, English README and diagrams, example report, stated scope and limitations, independent final code review, no change to the upstream platform or public portfolio without separate direction.

## Independent review outcome
Approved before implementation. Incorporated constraints: score exact state and durable journal separately; never expose oracle or administrative state to an adapter; enforce paired identities and fail closed on invalid/missing evidence; show per-case/family losses and do not infer real model performance. Keep the upstream platform's read/search and orchestrated report save separate from the laboratory's synthetic ticket tools. An upstream aggregate can support a provenance note, but cannot substitute for a fresh trace.
