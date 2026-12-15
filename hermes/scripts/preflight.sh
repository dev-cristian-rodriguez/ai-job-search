#!/usr/bin/env bash
# Runs before every job-hunter-daily cron run; Hermes puts this output into the agent's prompt.
# Installed into ~/.hermes/scripts/job-hunter-preflight.sh by hermes/install.sh (@JOB_HUNTER_CLI@ baked in).
set -uo pipefail
JH="${JOB_HUNTER_CLI:-@JOB_HUNTER_CLI@}"

if ! health="$("$JH" health 2>&1)"; then
  echo "BACKEND DOWN — do not process any email this run. Details: $health"
  exit 0
fi
echo "Backend: ok"
echo
echo "Search profile:"
"$JH" profile 2>&1 || echo "(no profile yet: set it with: job-hunter profile --file profile.json)"
echo
echo "Pipeline counts:"
"$JH" list --limit 1 >/dev/null 2>&1 && python3 - "$JH" <<'PY'
import json, subprocess, sys
out = subprocess.run([sys.argv[1], "list", "--limit", "500"], capture_output=True, text=True).stdout
items = json.loads(out).get("items", [])
counts = {}
for item in items:
    counts[item["status"]] = counts.get(item["status"], 0) + 1
print(", ".join(f"{k}: {v}" for k, v in sorted(counts.items())) or "empty")
PY
