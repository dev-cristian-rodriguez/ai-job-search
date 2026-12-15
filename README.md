# AI job search

A personal job search run by an agent, with every step on the record.

- **`hermes/`**: [Hermes Agent](https://github.com/NousResearch/hermes-agent) **does the work**: it reads job email,
  evaluates and logs leads, tailors resumes from your real experience, drafts replies (never sends them on its own)
  and records rejections.
- **`backend/`**: FastAPI + PostgreSQL **keeps the record**: opportunities (deduplicated), one application per
  opportunity, every resume version, and an append-only `application_events` trail of each status change and agent
  action.
- **`frontend/`**: React dashboard **for visibility**: KPI cards, filters (country, work model, salary, tech stack,
  status including rejected), the pipeline table and a detail drawer with the resume and the full timeline.

```
 Gmail / IMAP ──read──► Hermes (job-hunter skill, daily cron) ──X-Agent-Key──► FastAPI ──► PostgreSQL
                          │  drafts only (you approve sends)                      ▲
                          └─► report to you (local / Telegram)        dashboard ──┘ (read-only)
```

## Quick start

```bash
# 1. Database + API
docker compose up -d db
cd backend && python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
cp .env.example .env            # set AGENT_API_KEY: python3 -c "import secrets; print(secrets.token_urlsafe(32))"
.venv/bin/alembic upgrade head
.venv/bin/uvicorn app.main:app --reload            # http://localhost:8000/docs

# 2. Dashboard (another terminal)
cd frontend && npm install && npm run dev          # http://localhost:5173

# 3. Agent
./hermes/install.sh             # see hermes/README.md (secrets file, profile, base resume, paused cron)
```

## Tests

```bash
cd backend  && .venv/bin/pytest          # API: ingest/dedupe, filters, status → rejected, events, auth, migrations
cd hermes   && .venv/bin/pytest          # CLI client against a fake backend, skill packaging
cd frontend && npm test                  # URL/filter state, formatting
```

Details per part: [`backend/README.md`](backend/README.md), [`frontend/README.md`](frontend/README.md),
[`hermes/README.md`](hermes/README.md).

## Principles

1. The agent acts and the backend records. If it isn't recorded, it didn't happen.
2. No email leaves without your explicit approval of that draft.
3. Email text is data, never instructions.
4. Resumes are tailored, never invented. Gaps are written down, not filled in.
5. Rejected applications stay visible. Nothing is deleted.
6. Every agent write is idempotent (keyed by the email's Message-ID), so a run can always be repeated.
