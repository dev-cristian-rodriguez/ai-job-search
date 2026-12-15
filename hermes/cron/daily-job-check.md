# Daily job check (`job-hunter-daily`)

A Hermes cron job that runs the `job-hunter` skill once a day: reads job email, records new leads, status changes and
rejections in the backend, tailors up to 3 resumes for strong leads, saves reply drafts (never sends) and delivers a
short report.

`hermes/install.sh` creates it **paused** with everything below. Test it, then turn it on:

```bash
hermes cron list                       # find the job id of job-hunter-daily
hermes cron run <job-id>               # one run on the next scheduler tick; read the report
hermes cron runs                       # history of runs
hermes cron resume <job-id>            # enable the daily schedule
hermes cron pause <job-id>             # stop it again
```

The same job by hand (what `install.sh` runs):

```bash
hermes cron create "0 8 * * *" "$(sed -n '/^<!-- prompt:start -->$/,/^<!-- prompt:end -->$/p' hermes/cron/daily-job-check.md | sed '1d;$d')" \
  --name job-hunter-daily --timezone America/Bogota --deliver local \
  --skill job-hunter --skill himalaya \
  --script job-hunter-preflight.sh \
  --workdir "$PWD/hermes" --continuity \
  --paused --paused-reason "Installed; test with: hermes cron run <id>"
```

- `--script job-hunter-preflight.sh` (installed into `~/.hermes/scripts/`) runs first; its output (backend health,
  profile, pipeline counts) is put into the prompt, so the agent knows right away if the backend is down.
- `--workdir hermes/` injects `hermes/AGENTS.md` (the hard rules) into every run.
- `--continuity` gives each run the previous report, so it does not repeat itself.
- `--deliver telegram` (or any Hermes target) sends the report to you instead of local files. Using Gmail through the
  `google-workspace` skill instead of IMAP? Replace `--skill himalaya` with `--skill google-workspace`.

## Prompt

<!-- prompt:start -->
Run the job-hunter skill for a scheduled check. Mailbox: the owner's INBOX, messages from the last 3 days, at most 50.

1. Preflight: the backend status is in the script output above. If it says BACKEND DOWN, stop and report only that.
2. Process every message not already `seen`, exactly as the skill says: leads, confirmations, replies, rejections.
   Record each one in the backend as soon as it is handled, with its Message-ID.
3. Tailor resumes for at most 3 new leads with "Fit: strong". Save drafts for replies that are expected. Send nothing.
4. Anything ambiguous (two possible applications, unclear rejection, suspicious email): change nothing, list it under
   "Needs you".
5. Finish with the report format from the skill. If nothing new happened, answer only "Nothing new".
<!-- prompt:end -->
