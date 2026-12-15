#!/usr/bin/env bash
# Installs the job-hunter agent into the Hermes of the current user:
#   - a virtualenv for the backend client (hermes/.venv) and the `job-hunter` command in ~/.local/bin
#   - the skill, linked (not copied) into ~/.hermes/skills/productivity/job-hunter: `git pull` updates it
#   - ~/.hermes/secrets/job-hunter.env (API URL + agent key), created once for you to fill in
#   - ~/.hermes/scripts/job-hunter-preflight.sh and the job-hunter-daily cron job, PAUSED
# An existing job-hunter-daily is left as it is; RECREATE=1 ./install.sh recreates it.
#   SCHEDULE="0 8 * * *"  TIMEZONE=America/Bogota  DELIVER=local|telegram|...  MAIL_SKILL=himalaya|google-workspace
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
BIN="$HOME/.local/bin"; SCRIPTS="$HOME/.hermes/scripts"; SECRETS="$HOME/.hermes/secrets"
SKILL_DIR="$HOME/.hermes/skills/productivity/job-hunter"
SCHEDULE="${SCHEDULE:-0 8 * * *}"
TIMEZONE="${TIMEZONE:-America/Bogota}"
DELIVER="${DELIVER:-local}"
MAIL_SKILL="${MAIL_SKILL:-himalaya}"
JOB=job-hunter-daily

[ "$(id -u)" = "0" ] && { echo "Run this as the user that runs Hermes, not as root."; exit 1; }
command -v hermes >/dev/null || { echo "hermes not found in PATH."; exit 1; }
mkdir -p "$BIN" "$SCRIPTS" "$SECRETS" "$(dirname "$SKILL_DIR")"
chmod 700 "$SECRETS"

# 1. Client + CLI
[ -x "$ROOT/.venv/bin/python" ] || python3 -m venv "$ROOT/.venv"
"$ROOT/.venv/bin/pip" install -q -r "$ROOT/scripts/requirements.txt"
printf '#!/usr/bin/env bash\nexec "%s/.venv/bin/python" "%s/scripts/backend_client.py" "$@"\n' "$ROOT" "$ROOT" > "$BIN/job-hunter"
chmod 755 "$BIN/job-hunter"
echo "[bin] job-hunter → $BIN/job-hunter"

# 2. Skill
if [ -L "$SKILL_DIR" ] || [ ! -e "$SKILL_DIR" ]; then
  ln -sfn "$ROOT/skills/job-hunter" "$SKILL_DIR"
  echo "[skill] $SKILL_DIR → $ROOT/skills/job-hunter"
else
  echo "[skill] $SKILL_DIR exists and is not a link: left as it is (remove it and run again to link this repo)"
fi

# 3. Secrets
if [ ! -s "$SECRETS/job-hunter.env" ]; then
  install -m 600 "$ROOT/.env.example" "$SECRETS/job-hunter.env"
  echo
  echo "Created $SECRETS/job-hunter.env. Put the backend URL and the same AGENT_API_KEY as backend/.env, then run again:"
  echo "  nano $SECRETS/job-hunter.env"
  exit 0
fi
chmod 600 "$SECRETS/job-hunter.env"
"$BIN/job-hunter" health >/dev/null 2>&1 && echo "[backend] reachable" \
  || echo "[backend] NOT reachable right now (start it, then: job-hunter health)"

# 4. Preflight + cron (paused)
sed "s#@JOB_HUNTER_CLI@#$BIN/job-hunter#" "$ROOT/scripts/preflight.sh" > "$SCRIPTS/job-hunter-preflight.sh"
chmod 755 "$SCRIPTS/job-hunter-preflight.sh"

PROMPT="$(sed -n '/^<!-- prompt:start -->$/,/^<!-- prompt:end -->$/p' "$ROOT/cron/daily-job-check.md" | sed '1d;$d')"
[ -n "$PROMPT" ] || { echo "No prompt found in cron/daily-job-check.md"; exit 1; }

# `hermes cron list` prints "  <id> [state]" then "  Name: <name>"; remove takes the id, never the name.
JOBS="$(hermes cron list --all </dev/null 2>/dev/null | awk '/^ +[0-9a-f]+ \[/ {id=$1} /^ +Name: / {print id, $2}' || true)"
IDS="$(printf '%s\n' "$JOBS" | awk -v n="$JOB" '$2 == n {print $1}')"
if [ -n "$IDS" ] && [ "${RECREATE:-0}" != "1" ]; then
  echo "[cron] $JOB already exists (left as it is; RECREATE=1 to rebuild it)"
else
  for id in $IDS; do hermes cron remove "$id" </dev/null >/dev/null 2>&1 || true; done
  hermes cron create "$SCHEDULE" "$PROMPT" --name "$JOB" --timezone "$TIMEZONE" --deliver "$DELIVER" \
    --skill job-hunter --skill "$MAIL_SKILL" --script job-hunter-preflight.sh \
    --workdir "$ROOT" --continuity \
    --paused --paused-reason "Installed; test with: hermes cron run <id>" </dev/null
  echo "[cron] $JOB created (paused) — $SCHEDULE $TIMEZONE → $DELIVER"
fi

echo
echo "Next: set your search profile once (job-hunter profile --file profile/profile.json),"
echo "store your base resume (job-hunter resume-save --title 'Base' --file profile/base-resume.md),"
echo "then test the cron: hermes cron list; hermes cron run <id>."
