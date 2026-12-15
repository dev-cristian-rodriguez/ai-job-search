# hermes — the job-hunter agent

[Hermes Agent](https://github.com/NousResearch/hermes-agent) does the work. This folder gives it the skill, the
rules, a CLI that records everything in the backend, and a scheduled run.

```
skills/job-hunter/SKILL.md      the procedure: read job email, evaluate leads, tailor resumes, draft replies, track rejections
skills/job-hunter/references/   extraction rules, rejection signals, resume-tailoring rules
AGENTS.md                       hard rules injected into every scheduled run
scripts/backend_client.py       the `job-hunter` CLI / Python client (httpx + X-Agent-Key)
scripts/preflight.sh            runs before each cron run: backend health, profile, pipeline counts
cron/daily-job-check.md         the scheduled prompt and how the cron job is created
install.sh                      installs all of the above into your Hermes (cron created PAUSED)
profile/                        examples of your search profile and base resume (real ones are git-ignored)
```

## What it will and won't do

| Does | Never does |
| --- | --- |
| Reads the inbox (`himalaya` or `google-workspace` skill) | Sends email on its own: replies are saved as **drafts**; it sends only when you approve that exact draft in a chat |
| Logs leads (deduplicated), confirmations, replies, interviews, offers | Deletes, moves or marks email as read |
| Marks rejections (`rejected` + `rejection_detected` event, with the Message-ID) | Adds experience you don't have to a resume |
| Tailors resumes from your base resume, listing gaps | Submits application forms |
| Reports what needs you | Guesses when an email could match two applications |

Every action is tied to the email's Message-ID, so a run that stops halfway can be repeated safely: the CLI answers
exit code `3` ("already recorded") for anything already done.

## Setup

1. Backend running and reachable (see `backend/README.md`), with `AGENT_API_KEY` set.
2. A mailbox skill configured in Hermes: `himalaya` (IMAP, see its `references/configuration.md`) or
   `google-workspace` (then install with `MAIL_SKILL=google-workspace`).
3. Install:
   ```bash
   ./hermes/install.sh                 # first run creates ~/.hermes/secrets/job-hunter.env and stops
   nano ~/.hermes/secrets/job-hunter.env   # JOB_HUNTER_API_URL + JOB_HUNTER_AGENT_KEY (= backend AGENT_API_KEY)
   ./hermes/install.sh                 # links the skill, installs `job-hunter`, creates the paused cron
   ```
   Options: `SCHEDULE="0 8 * * *" TIMEZONE=America/Bogota DELIVER=telegram MAIL_SKILL=himalaya ./hermes/install.sh`.
   `RECREATE=1` rebuilds an existing cron job.
4. Tell it who you are, once:
   ```bash
   cp hermes/profile/profile.example.json hermes/profile/profile.json        # edit it
   cp hermes/profile/base-resume.example.md hermes/profile/base-resume.md    # your real resume
   job-hunter profile --file hermes/profile/profile.json
   job-hunter resume-save --title "Base resume" --file hermes/profile/base-resume.md
   ```
5. Try it in a chat first (`hermes`, then "check my job emails with the job-hunter skill"), then the cron:
   `hermes cron list` → `hermes cron run <id>` → read the report → `hermes cron resume <id>`.

## Tests

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
.venv/bin/pytest                    # offline: fake backend, skill/prompt packaging checks
```
