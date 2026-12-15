# backend — Job Hunter API

FastAPI + async SQLAlchemy 2.0 + Pydantic v2 + Alembic + PostgreSQL. It stores what Hermes does (leads,
applications, resume versions, status changes, agent actions) and serves it to the dashboard.

## Run

```bash
docker compose up -d db                        # from the repo root: PostgreSQL on 127.0.0.1:5432
cd backend
python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
cp .env.example .env                           # set AGENT_API_KEY (see the comment inside)
.venv/bin/alembic upgrade head                 # create / migrate the schema
.venv/bin/uvicorn app.main:app --reload        # http://localhost:8000/docs
```

New migration after changing a model: `.venv/bin/alembic revision --autogenerate -m "what changed"`, review it,
then `alembic upgrade head`. `tests/test_migrations.py` fails if the migrations and the models disagree.

## Tests

```bash
.venv/bin/pytest                                # throwaway SQLite, no services needed
TEST_DATABASE_URL=postgresql+asyncpg://jobhunter:jobhunter@localhost:5432/jobhunter_test .venv/bin/pytest
```

The second form runs the same suite on PostgreSQL (JSONB `@>` tag filter, GIN index). `docker compose` creates the
`jobhunter_test` database on first start.

## Auth

| Header | Who | Needed for |
| --- | --- | --- |
| `X-Agent-Key` = `AGENT_API_KEY` | Hermes | every write (`POST`, `PATCH`, `PUT`). Unset key = writes answer 503 |
| `X-View-Key` = `VIEW_API_KEY` | dashboard | reads, only when `VIEW_API_KEY` is set (open otherwise; keep the API on localhost then) |

## Endpoints

| Method | Path | What |
| --- | --- | --- |
| GET | `/health` | API + database check (503 if the DB is unreachable) |
| POST | `/api/ingest/opportunities` | Create or merge a lead. 201 new (+ `discovered` application + `opportunity_created` event), 200 duplicate (gaps filled, stack merged, status untouched) |
| GET | `/api/opportunities` | Opportunities with their application status, same filters |
| GET | `/api/applications` | Filters: `status`, `country`, `remote_type`, `tech_stack` (repeatable or comma-separated; tags must all match), `min_salary`, `q`; `sort` (`updated_at`, `created_at`, `applied_at`, `company`, `salary`), `order`, `limit`, `offset` |
| GET | `/api/applications/stats` | Counts per status for the KPI cards (all filters except `status`) |
| GET | `/api/applications/{id}` | Application + opportunity + chronological events + every resume version |
| PATCH | `/api/applications/{id}/status` | `{status, event_type: status_changed\|rejection_detected, summary, email_reference}`; logs the event. 409 when already in that status or the same `email_reference` was already applied |
| POST | `/api/applications/{id}/events` | Log `email_drafted`, `email_sent`, `reply_detected`, `resume_tailored`, `note`. 409 on a repeated `(type, email_reference)` |
| GET | `/api/events?email_reference=` | Has this email already been handled? |
| POST | `/api/resumes` | Store a version; with `application_id` it is linked and a `resume_tailored` event is logged |
| GET | `/api/resumes`, `/api/resumes/{id}` | `?base=true` lists base resumes (no opportunity) |
| GET/PUT | `/api/profile` | Search profile: target countries, remote only, salary floor, preferred stack |

## Design notes

- **Dedupe**: `company|title|country`, normalized (case, punctuation, accents), so the same job from LinkedIn and the
  careers page becomes one row. The first sighting wins; later ones only fill empty fields and add stack tags.
  Callers can pass their own `dedupe_key`.
- **Audit trail**: `application_events` is append-only; status changes only happen through `PATCH /status`, which
  always writes the event in the same transaction. Nothing is ever deleted: `rejected` and `archived` stay listed.
- **Idempotency**: `email_reference` (the email's Message-ID) makes agent retries safe: the same email can't
  reject, re-open or log twice.
- **Transitions**: any status can move to any other (a recruiter can re-open a rejected application), but a no-op
  move is refused and `applied_at` is set once.
- **Salary filter**: `coalesce(salary_max, salary_min) >= min_salary`; unknown salaries are left out while the filter
  is on. Currencies are not converted.
- Enums are stored as `VARCHAR` + `CHECK`, so adding a status is a plain migration.
