#!/usr/bin/env bash
# Run only against a local Docker Engine. Creates a fresh, uniquely named Compose project.
set -euo pipefail
if [ "$#" -ne 1 ]; then echo "Usage: bash bridge/capture.sh ABSOLUTE_NEW_JSON_PATH" >&2; exit 2; fi
out=$1
case "$out" in /*) ;; *) echo "Output path must be absolute" >&2; exit 2;; esac
test ! -e "$out" && test ! -L "$out"
context=$(docker context show)
endpoint=$(docker context inspect "$context" --format '{{.Endpoints.docker.Host}}')
case "$endpoint" in unix://*) ;; *) echo "Local Unix Docker socket required" >&2; exit 2;; esac
test -z "${DOCKER_HOST:-}"
unset OPENAI_API_KEY ANTHROPIC_API_KEY
here=$(cd "$(dirname "$0")" && pwd)
scratch=$(mktemp -d "${EVAL_CAPTURE_TMPDIR:-$HOME}/.atp-eval.XXXXXX")
project="atp-eval-$(basename "$scratch" | tr '[:upper:]' '[:lower:]' | tr -cd 'a-z0-9' | tail -c 16)"
compose=(docker compose -p "$project" -f compose.yaml -f compose.demo.yaml)
cleanup() {
  if [ -f "$scratch/repo/.env" ]; then
    (cd "$scratch/repo" && "${compose[@]}" down -v --remove-orphans >&2) || printf "Warning: check cleanup for Compose project %s\n" "$project" >&2
  fi
  rm -rf -- "$scratch"
}
trap cleanup EXIT
pin=3b296351ef225bd94217d348e6f4516fde8b6b60
git init -q "$scratch/repo"
cd "$scratch/repo"
git fetch -q --depth=1 https://github.com/WYLLLY/ai-task-execution-platform.git "$pin"
git checkout -q --detach FETCH_HEAD
test "$(git rev-parse HEAD)" = "$pin"
python3 - "$here/export_test_tail.txt" <<'PY'
from pathlib import Path
import sys
p = Path("tests/integration/test_workflow_e2e.py")
s = p.read_text()
needle = '        assert await c.scalar(text("SELECT count(*) FROM external_calls")) == 3\n'
assert s.count(needle) == 1
p.write_text(s.replace(needle, needle + "\n" + Path(sys.argv[1]).read_text(), 1))
PY
python3 scripts/dev_secrets.py >&2
python3 scripts/demo_secrets.py
# Random local port to avoid unrelated user services. Docker will still fail if a race takes it.
export API_PORT
API_PORT=$(python3 -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1",0)); print(s.getsockname()[1])')
"${compose[@]}" up --build --wait --wait-timeout 180 api demo >&2
"${compose[@]}" build test >&2
"${compose[@]}" run --rm --no-deps test pytest -q -s -p no:cacheprovider tests/integration/test_workflow_e2e.py::test_complete_workflow_restarts_between_every_unit_with_lost_final_response | tee "$scratch/pytest.log" >&2
python3 - "$scratch/pytest.log" "$out" <<'PY'
import json
from pathlib import Path
import sys
lines = Path(sys.argv[1]).read_text().splitlines()
prefix = "ATP_REPLAY_EVIDENCE="
reports = [line[len(prefix):] for line in lines if line.startswith(prefix)]
assert len(reports) == 1, "Exactly one observation is required"
assert any("1 passed" in line for line in lines), "Upstream scenario did not pass"
with Path(sys.argv[2]).open("x") as output:
    json.dump(json.loads(reports[0]), output, indent=2, sort_keys=True)
    output.write("\n")
PY
