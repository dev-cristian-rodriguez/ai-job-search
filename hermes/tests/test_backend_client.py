"""Offline: a fake backend (httpx.MockTransport) records what the client sends."""

import json
import sys
from pathlib import Path

import httpx
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import backend_client as bc  # noqa: E402


class FakeBackend:
    def __init__(self):
        self.requests: list[httpx.Request] = []
        self.routes: dict[tuple[str, str], tuple[int, object]] = {}

    def on(self, method: str, path: str, status: int, body: object) -> None:
        self.routes[(method, path)] = (status, body)

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        status, body = self.routes.get((request.method, request.url.path), (404, {"detail": "Not Found"}))
        return httpx.Response(status, json=body)


@pytest.fixture
def backend():
    return FakeBackend()


@pytest.fixture
def client(backend):
    return bc.BackendClient("http://api.test", "secret", transport=httpx.MockTransport(backend))


def app_item(app_id, company, title, status="applied"):
    return {"id": app_id, "status": status, "updated_at": "2026-12-01T00:00:00Z",
            "opportunity": {"company": company, "title": title}}


def test_every_request_carries_the_agent_key(client, backend):
    backend.on("GET", "/health", 200, {"status": "ok"})
    client.health()
    assert backend.requests[0].headers["X-Agent-Key"] == "secret"


def test_missing_key_is_refused():
    with pytest.raises(ValueError, match="JOB_HUNTER_AGENT_KEY"):
        bc.BackendClient("http://api.test", "")


def test_mark_rejected_sends_rejection_event(client, backend):
    backend.on("PATCH", "/api/applications/7/status", 200, {"application": {}, "event": {}})
    client.mark_rejected(7, summary="Not moving forward", email_reference="<r@x>")
    body = json.loads(backend.requests[0].content)
    assert body == {"status": "rejected", "event_type": "rejection_detected", "summary": "Not moving forward",
                    "email_reference": "<r@x>", "actor": "hermes"}


def test_status_events_cannot_be_logged_as_plain_events(client):
    with pytest.raises(ValueError):
        client.log_event(1, "rejection_detected", "x")
    with pytest.raises(ValueError):
        client.set_status(1, "ghosted")


def test_conflict_is_reported_as_already_recorded(client, backend, capsys):
    backend.on("POST", "/api/applications/3/events", 409, {"detail": {"message": "Already recorded", "event_id": 9}})
    code = bc.run(["event", "3", "reply_detected", "--summary", "r", "--email-ref", "<m@x>"], client=client)
    assert code == bc.EXIT_CONFLICT
    assert json.loads(capsys.readouterr().out)["already_recorded"] is True


def test_not_found_exit_code(client, capsys):
    assert bc.run(["show", "42"], client=client) == bc.EXIT_NOT_FOUND


def test_seen(client, backend, capsys):
    backend.on("GET", "/api/events", 200, [{"id": 1, "event_type": "note"}])
    assert bc.run(["seen", "<m@x>"], client=client) == 0
    assert json.loads(capsys.readouterr().out)["seen"] is True
    assert backend.requests[0].url.params["email_reference"] == "<m@x>"


def test_list_drops_empty_filters_and_repeats_lists(client, backend):
    backend.on("GET", "/api/applications", 200, {"items": [], "total": 0})
    bc.run(["list", "--status", "applied", "--status", "rejected", "--tech", "python"], client=client)
    params = backend.requests[0].url.params
    assert params.get_list("status") == ["applied", "rejected"]
    assert params.get_list("tech_stack") == ["python"]
    assert "q" not in params and "country" not in params


def test_match_ignores_company_suffixes_and_closed_applications(client, backend):
    backend.on("GET", "/api/applications", 200, {"items": [
        app_item(1, "Acme, Inc.", "Senior Backend Engineer"),
        app_item(2, "ACME", "Frontend Engineer", status="interview"),
        app_item(3, "Acme Robotics", "Backend Engineer"),       # different company
        app_item(4, "Acme LLC", "Backend Engineer", status="rejected"),  # already closed
    ], "total": 4})
    found = client.match_applications("acme inc", title="Backend Engineer")
    assert [a["id"] for a in found] == [1, 2]
    assert [a["id"] for a in client.match_applications("Acme", active_only=False)][-1] == 4


@pytest.mark.parametrize("name", ["Globex S.A.S.", "globex sas", "Globex, Inc.", "GLOBEX Ltd"])
def test_company_core_strips_legal_suffixes(name):
    assert bc._company_core(name) == "globex"


def test_ingest_from_stdin(client, backend, monkeypatch):
    backend.on("POST", "/api/ingest/opportunities", 201, {"created": True})
    monkeypatch.setattr(sys, "stdin", __import__("io").StringIO('{"source": "x", "title": "t", "company": "c"}'))
    assert bc.run(["ingest", "--file", "-"], client=client) == 0
    assert json.loads(backend.requests[0].content)["company"] == "c"


def test_resume_save_reads_markdown_file(client, backend, tmp_path):
    backend.on("POST", "/api/resumes", 201, {"id": 5})
    resume = tmp_path / "r.md"
    resume.write_text("# Jane\n")
    assert bc.run(["resume-save", "--title", "Acme", "--file", str(resume), "--application-id", "3",
                   "--notes", "Payments first"], client=client) == 0
    body = json.loads(backend.requests[0].content)
    assert body["content_markdown"] == "# Jane\n" and body["application_id"] == 3


def test_env_file_is_read_when_env_vars_are_missing(tmp_path, monkeypatch):
    secrets = tmp_path / "job-hunter.env"
    secrets.write_text('# comment\nJOB_HUNTER_API_URL=http://vps:9000\nJOB_HUNTER_AGENT_KEY="k1"\n')
    monkeypatch.setattr(bc, "SECRETS_FILE", secrets)
    monkeypatch.delenv("JOB_HUNTER_API_URL", raising=False)
    monkeypatch.delenv("JOB_HUNTER_AGENT_KEY", raising=False)
    client = bc.BackendClient.from_env()
    assert str(client._http.base_url) == "http://vps:9000"
    assert client._http.headers["X-Agent-Key"] == "k1"

