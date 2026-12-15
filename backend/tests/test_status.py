from tests.conftest import AGENT, ingest


async def test_rejection_detected_moves_to_rejected_and_logs_event(client):
    app_id = (await ingest(client))["application_id"]
    await client.patch(f"/api/applications/{app_id}/status", json={"status": "applied"}, headers=AGENT)

    response = await client.patch(
        f"/api/applications/{app_id}/status",
        json={
            "status": "rejected",
            "event_type": "rejection_detected",
            "summary": "Acme: 'decided to move forward with other candidates'",
            "email_reference": "<abc123@mail.acme.com>",
        },
        headers=AGENT,
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["application"]["status"] == "rejected"
    assert body["event"]["event_type"] == "rejection_detected"
    assert (body["event"]["from_status"], body["event"]["to_status"]) == ("applied", "rejected")

    detail = (await client.get(f"/api/applications/{app_id}")).json()
    assert [e["event_type"] for e in detail["events"]] == [
        "opportunity_created",
        "status_changed",
        "rejection_detected",
    ]
    # Still listed: rejected applications are never hidden or deleted.
    assert (await client.get("/api/applications")).json()["total"] == 1


async def test_applied_at_is_set_once(client):
    app_id = (await ingest(client))["application_id"]
    first = (
        await client.patch(f"/api/applications/{app_id}/status", json={"status": "applied"}, headers=AGENT)
    ).json()
    applied_at = first["application"]["applied_at"]
    assert applied_at is not None
    await client.patch(f"/api/applications/{app_id}/status", json={"status": "screening"}, headers=AGENT)
    again = (
        await client.patch(f"/api/applications/{app_id}/status", json={"status": "applied"}, headers=AGENT)
    ).json()
    assert again["application"]["applied_at"] == applied_at


async def test_same_status_is_a_conflict(client):
    app_id = (await ingest(client))["application_id"]
    response = await client.patch(f"/api/applications/{app_id}/status", json={"status": "discovered"}, headers=AGENT)
    assert response.status_code == 409


async def test_same_rejection_email_twice_is_a_conflict(client):
    app_id = (await ingest(client))["application_id"]
    payload = {"status": "rejected", "event_type": "rejection_detected", "email_reference": "<r1@x>"}
    assert (await client.patch(f"/api/applications/{app_id}/status", json=payload, headers=AGENT)).status_code == 200
    # Re-opened by a recruiter, then the cron sees the old rejection email again: must not re-reject.
    await client.patch(f"/api/applications/{app_id}/status", json={"status": "screening"}, headers=AGENT)
    again = await client.patch(f"/api/applications/{app_id}/status", json=payload, headers=AGENT)
    assert again.status_code == 409
    assert "event_id" in again.json()["detail"]
    detail = (await client.get(f"/api/applications/{app_id}")).json()
    assert detail["status"] == "screening"


async def test_rejection_event_requires_rejected_status(client):
    app_id = (await ingest(client))["application_id"]
    response = await client.patch(
        f"/api/applications/{app_id}/status",
        json={"status": "interview", "event_type": "rejection_detected"},
        headers=AGENT,
    )
    assert response.status_code == 422


async def test_rejected_can_be_reopened(client):
    app_id = (await ingest(client))["application_id"]
    await client.patch(f"/api/applications/{app_id}/status", json={"status": "rejected"}, headers=AGENT)
    response = await client.patch(f"/api/applications/{app_id}/status", json={"status": "interview"}, headers=AGENT)
    assert response.status_code == 200
    assert response.json()["event"]["from_status"] == "rejected"


async def test_unknown_application_is_404(client):
    response = await client.patch("/api/applications/999/status", json={"status": "applied"}, headers=AGENT)
    assert response.status_code == 404
