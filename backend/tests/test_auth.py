from app.core.config import Settings, get_settings
from tests.conftest import AGENT, opportunity

WRITES = [
    ("post", "/api/ingest/opportunities", opportunity()),
    ("patch", "/api/applications/1/status", {"status": "applied"}),
    ("post", "/api/applications/1/events", {"event_type": "note", "summary": "x"}),
    ("post", "/api/resumes", {"title": "x", "content_markdown": "y"}),
    ("put", "/api/profile", {"name": "x", "email": "x@x.co"}),
]


async def test_writes_need_the_agent_key(client):
    for method, path, body in WRITES:
        missing = await client.request(method, path, json=body)
        wrong = await client.request(method, path, json=body, headers={"X-Agent-Key": "nope"})
        assert missing.status_code == 401, path
        assert wrong.status_code == 401, path


async def test_writes_fail_closed_without_a_configured_key(client, settings):
    app = client._transport.app  # type: ignore[attr-defined]
    app.dependency_overrides[get_settings] = lambda: settings.model_copy(update={"agent_api_key": ""})
    response = await client.post("/api/ingest/opportunities", json=opportunity(), headers=AGENT)
    assert response.status_code == 503


async def test_view_key_protects_reads_when_set(client, settings):
    app = client._transport.app  # type: ignore[attr-defined]
    app.dependency_overrides[get_settings] = lambda: settings.model_copy(update={"view_api_key": "view"})
    assert (await client.get("/api/applications")).status_code == 401
    assert (await client.get("/api/applications", headers={"X-View-Key": "view"})).status_code == 200
    assert (await client.get("/api/applications", headers=AGENT)).status_code == 200
    assert (await client.get("/health")).status_code == 200


def test_cors_origins_parse_from_comma_separated_env(monkeypatch):
    monkeypatch.setenv("CORS_ORIGINS", "http://a.test, http://b.test")
    assert Settings(_env_file=None).cors_origins == ["http://a.test", "http://b.test"]
