from tests.conftest import AGENT, ingest


async def test_log_agent_events_in_order(client):
    app_id = (await ingest(client))["application_id"]
    for event_type, ref in [("email_drafted", "draft-1"), ("email_sent", "<sent-1@me>"), ("reply_detected", "<re-1@acme>")]:
        response = await client.post(
            f"/api/applications/{app_id}/events",
            json={"event_type": event_type, "summary": f"{event_type} summary", "email_reference": ref},
            headers=AGENT,
        )
        assert response.status_code == 201, response.text
    await client.post(
        f"/api/applications/{app_id}/events", json={"event_type": "note", "summary": "Referred by Ana"}, headers=AGENT
    )

    events = (await client.get(f"/api/applications/{app_id}")).json()["events"]
    assert [e["event_type"] for e in events] == [
        "opportunity_created",
        "email_drafted",
        "email_sent",
        "reply_detected",
        "note",
    ]
    assert events[-1]["actor"] == "hermes"


async def test_duplicate_email_reference_is_a_conflict(client):
    app_id = (await ingest(client))["application_id"]
    payload = {"event_type": "reply_detected", "summary": "Recruiter replied", "email_reference": "<m1@x>"}
    assert (await client.post(f"/api/applications/{app_id}/events", json=payload, headers=AGENT)).status_code == 201
    assert (await client.post(f"/api/applications/{app_id}/events", json=payload, headers=AGENT)).status_code == 409


async def test_status_events_cannot_be_logged_directly(client):
    app_id = (await ingest(client))["application_id"]
    for event_type in ("status_changed", "rejection_detected", "opportunity_created"):
        response = await client.post(
            f"/api/applications/{app_id}/events", json={"event_type": event_type, "summary": "x"}, headers=AGENT
        )
        assert response.status_code == 422


async def test_events_searchable_by_email_reference(client):
    app_id = (await ingest(client))["application_id"]
    await client.post(
        f"/api/applications/{app_id}/events",
        json={"event_type": "reply_detected", "summary": "r", "email_reference": "<find-me@x>"},
        headers=AGENT,
    )
    found = (await client.get("/api/events", params={"email_reference": "<find-me@x>"})).json()
    assert len(found) == 1 and found[0]["application_id"] == app_id
    assert (await client.get("/api/events", params={"email_reference": "<nope@x>"})).json() == []


async def test_event_touches_application_updated_at(client):
    app_id = (await ingest(client))["application_id"]
    before = (await client.get(f"/api/applications/{app_id}")).json()["updated_at"]
    await client.post(f"/api/applications/{app_id}/events", json={"event_type": "note", "summary": "x"}, headers=AGENT)
    after = (await client.get(f"/api/applications/{app_id}")).json()["updated_at"]
    assert after > before


async def test_tailored_resume_links_application_and_logs_event(client):
    created = await ingest(client)
    app_id = created["application_id"]
    response = await client.post(
        "/api/resumes",
        json={
            "application_id": app_id,
            "title": "Acme — backend",
            "content_markdown": "# Jane Doe\n\n- Python, FastAPI",
            "tailoring_notes": "Led with payments work",
        },
        headers=AGENT,
    )
    assert response.status_code == 201, response.text
    resume = response.json()
    assert resume["opportunity_id"] == created["opportunity"]["id"]

    detail = (await client.get(f"/api/applications/{app_id}")).json()
    assert detail["resume"]["id"] == resume["id"]
    assert detail["resumes"][0]["content_markdown"].startswith("# Jane Doe")
    assert detail["events"][-1]["event_type"] == "resume_tailored"

    fetched = (await client.get(f"/api/resumes/{resume['id']}")).json()
    assert fetched["tailoring_notes"] == "Led with payments work"


async def test_base_resume_and_validation(client):
    base = await client.post("/api/resumes", json={"title": "Base", "content_markdown": "# Me"}, headers=AGENT)
    assert base.status_code == 201 and base.json()["opportunity_id"] is None
    listed = (await client.get("/api/resumes", params={"base": "true"})).json()
    assert [r["title"] for r in listed] == ["Base"]
    missing = await client.post(
        "/api/resumes", json={"title": "x", "content_markdown": "y", "application_id": 99}, headers=AGENT
    )
    assert missing.status_code == 404
    assert (await client.get("/api/resumes/999")).status_code == 404


async def test_profile_roundtrip(client):
    assert (await client.get("/api/profile")).status_code == 404
    payload = {
        "name": "Jane",
        "email": "jane@example.com",
        "target_countries": ["US", "CO"],
        "remote_only": True,
        "min_salary": 90000,
        "currency": "usd",
        "preferred_stack": ["Python", "React"],
    }
    assert (await client.put("/api/profile", json=payload, headers=AGENT)).status_code == 200
    profile = (await client.get("/api/profile")).json()
    assert profile["currency"] == "USD" and profile["preferred_stack"] == ["python", "react"]
    payload["min_salary"] = 100000
    updated = (await client.put("/api/profile", json=payload, headers=AGENT)).json()
    assert updated["id"] == profile["id"] and updated["min_salary"] == 100000
