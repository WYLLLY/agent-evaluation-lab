# AI Task Execution replay

The core lab compares scripted ticket workflows; it does not report how well the
existing AI Task Execution Platform performs. This separate bridge exercises
one named upstream synthetic workflow and independently checks its persisted
report delivery.

- Source: [pinned AI Task Execution commit](https://github.com/WYLLLY/ai-task-execution-platform/commit/3b296351ef225bd94217d348e6f4516fde8b6b60).
- Base scenario: the upstream E2E test for worker restarts and a lost final
  response. That test reconstructs worker/executor instances in the same pytest
  process; it is not a process or container restart drill. The capture script
  extends one disposable copy of the test with read-only checks; it does not
  change the upstream application or repository.
- Oracle: independent PostgreSQL report store and invocation journal. The
  stored payload is hashed and checked against the journal; the effect and
  operation identities must also match the application's terminal receipt.
  The exported JSON contains only the observed counts and these check results,
  not report content, identifiers, connection strings or credentials.
- No hosted inference is called. The upstream uses its local HTTP simulator.
  The bridge has no production access. This one observation does not validate
  other workflows, workload capacity or real models.

## Reproduce

Use a local Docker Engine and Compose, Git, Bash and Python 3.11+. The first
capture needs network access to fetch the public source and build dependencies.
It creates temporary local secrets in a disposable checkout, uses a unique
Compose project and cleans up its own containers and volumes. No cloud
deployment is involved. Use a dedicated test Docker context: upstream Compose
uses shared image tags within that Docker daemon.

```bash
bash bridge/capture.sh "$(pwd)/upstream-replay.json"
python3 bridge/replay.py upstream-replay.json
python3 -m unittest discover -s bridge
```

The observation is an assertion-backed summary, not the raw journal or a
cryptographically signed record from upstream. Re-run the capture for independent
confirmation. The replay verdict never enters the scripted suite comparison.

## Checked-in example

The [checked-in observation](../examples/upstream-observation.json) was captured
locally on 6 December 2026: the workflow succeeded after the lost response,
with one journaled invocation and exactly one persisted report effect. The
database payload digest, invocation journal and application receipt agreed.
