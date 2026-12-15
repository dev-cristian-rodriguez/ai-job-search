#!/usr/bin/env python3
"""Job Hunter backend client: what Hermes uses to record everything it does.

As a library:
    from backend_client import BackendClient
    client = BackendClient.from_env()
    client.ingest_opportunity({...})

As a CLI (installed as `job-hunter` by hermes/install.sh). Every command prints JSON on stdout.
Exit codes: 0 ok · 3 already recorded (409: treat as done, not as a failure) · 4 not found · 1 any other error.

    job-hunter health
    job-hunter profile                                  # search preferences to match leads against
    job-hunter seen "<message-id@mail>"                 # was this email already handled?
    job-hunter ingest --file lead.json                  # or --json '{...}' or - for stdin
    job-hunter list --status applied --q acme
    job-hunter match --company "Acme" [--title "Backend"]
    job-hunter show 12
    job-hunter status 12 rejected --rejection --summary "..." --email-ref "<id@mail>"
    job-hunter event 12 email_drafted --summary "..." --email-ref "draft:<id>"
    job-hunter resume-base                              # the newest base resume (markdown)
    job-hunter resume-save --application-id 12 --title "Acme backend" --file r.md --notes "..."

Configuration: JOB_HUNTER_API_URL and JOB_HUNTER_AGENT_KEY from the environment, or else from
~/.hermes/secrets/job-hunter.env (KEY=VALUE lines).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any

import httpx

SECRETS_FILE = Path.home() / ".hermes" / "secrets" / "job-hunter.env"
DEFAULT_URL = "http://localhost:8000"
STATUSES = ("discovered", "tailoring", "applied", "screening", "interview", "offer", "rejected", "archived")
ACTIVE = ("discovered", "tailoring", "applied", "screening", "interview")
LOGGABLE_EVENTS = ("email_drafted", "email_sent", "reply_detected", "resume_tailored", "note")
REMOTE_TYPES = ("remote", "hybrid", "onsite", "unknown")

EXIT_OK, EXIT_ERROR, EXIT_CONFLICT, EXIT_NOT_FOUND = 0, 1, 3, 4


class ApiError(Exception):
    def __init__(self, status: int, detail: Any):
        super().__init__(f"HTTP {status}: {detail}")
        self.status = status
        self.detail = detail

    @property
    def conflict(self) -> bool:
        return self.status == 409


def load_env_file(path: Path | None = None) -> dict[str, str]:
    path = path or SECRETS_FILE
    values: dict[str, str] = {}
    if not path.is_file():
        return values
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def _norm(text: str | None) -> str:
    text = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


_COMPANY_SUFFIXES = {"inc", "llc", "ltd", "gmbh", "sa", "sas", "sl", "srl", "corp", "corporation", "co", "bv", "ag",
                     "plc", "limited", "company"}


def _company_core(name: str | None) -> str:
    """'Globex S.A.S.' -> 'globex', 'Acme, Inc.' -> 'acme'. Dots are dropped first so S.A.S. becomes sas."""
    words = [w for w in _norm((name or "").replace(".", "")).split() if w not in _COMPANY_SUFFIXES]
    return " ".join(words)


class BackendClient:
    def __init__(self, base_url: str, agent_key: str, *, transport: httpx.BaseTransport | None = None,
                 timeout: float = 20.0):
        if not agent_key:
            raise ValueError("JOB_HUNTER_AGENT_KEY is not set (env or ~/.hermes/secrets/job-hunter.env)")
        self._http = httpx.Client(
            base_url=base_url.rstrip("/"),
            headers={"X-Agent-Key": agent_key, "User-Agent": "job-hunter-hermes/0.1"},
            timeout=timeout,
            transport=transport,
        )

    @classmethod
    def from_env(cls, **kwargs: Any) -> "BackendClient":
        file_values = load_env_file()
        url = os.environ.get("JOB_HUNTER_API_URL") or file_values.get("JOB_HUNTER_API_URL") or DEFAULT_URL
        key = os.environ.get("JOB_HUNTER_AGENT_KEY") or file_values.get("JOB_HUNTER_AGENT_KEY") or ""
        return cls(url, key, **kwargs)

    def close(self) -> None:
        self._http.close()

    def __enter__(self) -> "BackendClient":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    def _request(self, method: str, path: str, **kwargs: Any) -> Any:
        response = self._http.request(method, path, **kwargs)
        if response.status_code >= 400:
            try:
                detail = response.json().get("detail", response.text)
            except ValueError:
                detail = response.text
            raise ApiError(response.status_code, detail)
        return response.json()

    # --- reads -----------------------------------------------------------------------------------------------
    def health(self) -> dict:
        return self._request("GET", "/health")

    def profile(self) -> dict:
        return self._request("GET", "/api/profile")

    def list_applications(self, **filters: Any) -> dict:
        params = {k: v for k, v in filters.items() if v not in (None, [], "")}
        return self._request("GET", "/api/applications", params=params)

    def get_application(self, application_id: int) -> dict:
        return self._request("GET", f"/api/applications/{application_id}")

    def events_for_email(self, email_reference: str) -> list[dict]:
        return self._request("GET", "/api/events", params={"email_reference": email_reference})

    def base_resume(self) -> dict | None:
        listed = self._request("GET", "/api/resumes", params={"base": "true"})
        if not listed:
            return None
        return self._request("GET", f"/api/resumes/{listed[0]['id']}")

    def match_applications(self, company: str, title: str | None = None, *, active_only: bool = True) -> list[dict]:
        """Applications whose company matches (suffixes like Inc/LLC ignored), best title match first."""
        core = _company_core(company)
        if not core:
            return []
        items = self.list_applications(q=core.split()[0], limit=200)["items"]
        matches = [a for a in items if _company_core(a["opportunity"]["company"]) == core]
        if active_only:
            matches = [a for a in matches if a["status"] in ACTIVE]
        if title:
            wanted = set(_norm(title).split())
            matches.sort(key=lambda a: -len(wanted & set(_norm(a["opportunity"]["title"]).split())))
        return matches

    # --- writes ----------------------------------------------------------------------------------------------
    def ingest_opportunity(self, opportunity: dict) -> dict:
        return self._request("POST", "/api/ingest/opportunities", json=opportunity)

    def set_status(self, application_id: int, status: str, *, rejection: bool = False, summary: str | None = None,
                   email_reference: str | None = None, actor: str = "hermes") -> dict:
        if status not in STATUSES:
            raise ValueError(f"unknown status {status!r}; expected one of {', '.join(STATUSES)}")
        body = {
            "status": status,
            "event_type": "rejection_detected" if rejection else "status_changed",
            "summary": summary,
            "email_reference": email_reference,
            "actor": actor,
        }
        return self._request("PATCH", f"/api/applications/{application_id}/status", json=body)

    def mark_rejected(self, application_id: int, *, summary: str, email_reference: str | None) -> dict:
        return self.set_status(application_id, "rejected", rejection=True, summary=summary,
                               email_reference=email_reference)

    def log_event(self, application_id: int, event_type: str, summary: str, *, email_reference: str | None = None,
                  actor: str = "hermes") -> dict:
        if event_type not in LOGGABLE_EVENTS:
            raise ValueError(f"event_type must be one of {', '.join(LOGGABLE_EVENTS)} (status changes use set_status)")
        body = {"event_type": event_type, "summary": summary, "email_reference": email_reference, "actor": actor}
        return self._request("POST", f"/api/applications/{application_id}/events", json=body)

    def save_resume(self, *, title: str, content_markdown: str, application_id: int | None = None,
                    opportunity_id: int | None = None, tailoring_notes: str | None = None) -> dict:
        body = {
            "title": title,
            "content_markdown": content_markdown,
            "application_id": application_id,
            "opportunity_id": opportunity_id,
            "tailoring_notes": tailoring_notes,
        }
        return self._request("POST", "/api/resumes", json=body)

    def put_profile(self, profile: dict) -> dict:
        return self._request("PUT", "/api/profile", json=profile)


# --- CLI -------------------------------------------------------------------------------------------------------

def _read_payload(args: argparse.Namespace) -> Any:
    if getattr(args, "json", None):
        return json.loads(args.json)
    source = getattr(args, "file", None)
    if source == "-" or source is None:
        return json.loads(sys.stdin.read())
    return json.loads(Path(source).read_text())


def _read_text(source: str) -> str:
    return sys.stdin.read() if source == "-" else Path(source).read_text()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="job-hunter", description="Record job-search activity in the backend.")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("health", help="Is the backend (and its database) up?")

    p = sub.add_parser("profile", help="Show the search profile, or set it with --file")
    p.add_argument("--file", help="JSON file with name, email, target_countries, remote_only, min_salary, ...")

    p = sub.add_parser("seen", help="Events already recorded for an email (Message-ID)")
    p.add_argument("email_reference")

    p = sub.add_parser("ingest", help="Create or merge an opportunity (deduplicated)")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--json", help="Opportunity as a JSON string")
    g.add_argument("--file", help="JSON file, or - for stdin")

    p = sub.add_parser("list", help="List applications with filters")
    p.add_argument("--status", action="append", choices=STATUSES)
    p.add_argument("--country", action="append")
    p.add_argument("--remote-type", action="append", choices=REMOTE_TYPES)
    p.add_argument("--tech", action="append", help="Tech stack tag (repeat: all must match)")
    p.add_argument("--min-salary", type=int)
    p.add_argument("--q", help="Search title, company, summary")
    p.add_argument("--limit", type=int, default=50)

    p = sub.add_parser("match", help="Find the active application(s) for a company, e.g. for a rejection email")
    p.add_argument("--company", required=True)
    p.add_argument("--title")
    p.add_argument("--include-closed", action="store_true", help="Also rejected/archived/offer")

    p = sub.add_parser("show", help="One application with its timeline and resumes")
    p.add_argument("application_id", type=int)

    p = sub.add_parser("status", help="Change an application's status (logs an event)")
    p.add_argument("application_id", type=int)
    p.add_argument("status", choices=STATUSES)
    p.add_argument("--rejection", action="store_true", help="Log as rejection_detected (status must be rejected)")
    p.add_argument("--summary")
    p.add_argument("--email-ref", help="Message-ID of the email that triggered it")

    p = sub.add_parser("event", help="Log an agent action on an application")
    p.add_argument("application_id", type=int)
    p.add_argument("event_type", choices=LOGGABLE_EVENTS)
    p.add_argument("--summary", required=True)
    p.add_argument("--email-ref")

    sub.add_parser("resume-base", help="Print the newest base resume")

    p = sub.add_parser("resume-save", help="Store a resume version (linked + logged when --application-id)")
    p.add_argument("--title", required=True)
    p.add_argument("--file", required=True, help="Markdown file, or - for stdin")
    p.add_argument("--application-id", type=int)
    p.add_argument("--opportunity-id", type=int)
    p.add_argument("--notes", help="What was emphasized, and any requirement the base resume does not cover")
    return parser


def run(argv: list[str] | None = None, client: BackendClient | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        client = client or BackendClient.from_env()
        result = _dispatch(client, args)
    except ApiError as exc:
        print(json.dumps({"error": exc.detail, "status": exc.status,
                          "already_recorded": exc.conflict}, ensure_ascii=False, default=str))
        if exc.conflict:
            return EXIT_CONFLICT
        return EXIT_NOT_FOUND if exc.status == 404 else EXIT_ERROR
    except (httpx.HTTPError, ValueError, OSError) as exc:
        print(json.dumps({"error": f"{type(exc).__name__}: {exc}"}, ensure_ascii=False))
        return EXIT_ERROR
    print(json.dumps(result, ensure_ascii=False, indent=2, default=str))
    return EXIT_OK


def _dispatch(client: BackendClient, args: argparse.Namespace) -> Any:
    match args.command:
        case "health":
            return client.health()
        case "profile":
            return client.put_profile(json.loads(Path(args.file).read_text())) if args.file else client.profile()
        case "seen":
            events = client.events_for_email(args.email_reference)
            return {"seen": bool(events), "events": events}
        case "ingest":
            return client.ingest_opportunity(_read_payload(args))
        case "list":
            return client.list_applications(
                status=args.status, country=args.country, remote_type=args.remote_type, tech_stack=args.tech,
                min_salary=args.min_salary, q=args.q, limit=args.limit,
            )
        case "match":
            found = client.match_applications(args.company, args.title, active_only=not args.include_closed)
            return {"count": len(found), "matches": [
                {"application_id": a["id"], "status": a["status"], "company": a["opportunity"]["company"],
                 "title": a["opportunity"]["title"], "updated_at": a["updated_at"]} for a in found
            ]}
        case "show":
            return client.get_application(args.application_id)
        case "status":
            return client.set_status(args.application_id, args.status, rejection=args.rejection,
                                     summary=args.summary, email_reference=args.email_ref)
        case "event":
            return client.log_event(args.application_id, args.event_type, args.summary, email_reference=args.email_ref)
        case "resume-base":
            return client.base_resume() or {"error": "No base resume stored yet (resume-save without --application-id)"}
        case "resume-save":
            return client.save_resume(
                title=args.title, content_markdown=_read_text(args.file), application_id=args.application_id,
                opportunity_id=args.opportunity_id, tailoring_notes=args.notes,
            )
    raise ValueError(f"unknown command {args.command}")


if __name__ == "__main__":
    sys.exit(run())
