from tests.conftest import AGENT, ingest, opportunity


async def test_health(client):
    response = await client.get("/health")
    assert response.json() == {"status": "ok", "database": "ok"}


async def test_ingest_creates_opportunity_application_and_event(client):
    response = await client.post("/api/ingest/opportunities", json=opportunity(), headers=AGENT)
    assert response.status_code == 201
    body = response.json()
    assert body["created"] is True
    assert body["application_status"] == "discovered"
    assert body["opportunity"]["dedupe_key"] == "acme|senior backend engineer|us"
    assert body["opportunity"]["tech_stack"] == ["python", "fastapi", "postgresql"]

    detail = (await client.get(f"/api/applications/{body['application_id']}")).json()
    assert [e["event_type"] for e in detail["events"]] == ["opportunity_created"]
    assert detail["events"][0]["to_status"] == "discovered"


async def test_ingest_deduplicates_cross_posted_job_and_fills_gaps(client):
    first = await ingest(client, salary_min=None, salary_max=None, summary=None, tech_stack=["python"])
    # Same job from another board: different punctuation/case, extra data.
    response = await client.post(
        "/api/ingest/opportunities",
        json=opportunity(
            source="company-site",
            company="ACME",
            title="Senior  Backend Engineer!",
            country="us",
            tech_stack=["Python", "Kafka"],
            summary="From the careers page.",
        ),
        headers=AGENT,
    )
    assert response.status_code == 200
    second = response.json()
    assert second["created"] is False
    assert second["application_id"] == first["application_id"]
    opp = second["opportunity"]
    assert opp["source"] == "linkedin-alert"  # first sighting wins
    assert opp["salary_min"] == 120000 and opp["summary"] == "From the careers page."  # gaps filled
    assert opp["tech_stack"] == ["python", "kafka"]

    listing = (await client.get("/api/applications")).json()
    assert listing["total"] == 1
    detail = (await client.get(f"/api/applications/{first['application_id']}")).json()
    assert len(detail["events"]) == 1  # a duplicate sighting adds no noise to the timeline


async def test_ingest_does_not_overwrite_status_of_existing_application(client):
    first = await ingest(client)
    await client.patch(
        f"/api/applications/{first['application_id']}/status", json={"status": "applied"}, headers=AGENT
    )
    again = await ingest(client)
    assert again["application_status"] == "applied"


async def test_explicit_dedupe_key_is_respected(client):
    a = await ingest(client, dedupe_key="greenhouse:42")
    b = await ingest(client, dedupe_key="greenhouse:43")
    assert a["application_id"] != b["application_id"]


async def test_ingest_validates_salary_range_and_enums(client):
    bad_range = await client.post(
        "/api/ingest/opportunities", json=opportunity(salary_min=200, salary_max=100), headers=AGENT
    )
    assert bad_range.status_code == 422
    bad_remote = await client.post("/api/ingest/opportunities", json=opportunity(remote_type="maybe"), headers=AGENT)
    assert bad_remote.status_code == 422


async def test_list_opportunities_includes_application_status(client):
    created = await ingest(client)
    rows = (await client.get("/api/opportunities")).json()
    assert rows[0]["application_id"] == created["application_id"]
    assert rows[0]["application_status"] == "discovered"
