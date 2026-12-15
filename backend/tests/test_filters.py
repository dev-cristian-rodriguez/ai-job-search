import pytest

from tests.conftest import AGENT, ingest


@pytest.fixture
async def seeded(client):
    ids = {}
    ids["acme"] = (await ingest(client))["application_id"]  # US remote python/fastapi/postgresql 120-150k
    ids["globex"] = (
        await ingest(
            client,
            company="Globex",
            title="Frontend Engineer",
            country="co",
            remote_type="hybrid",
            salary_min=50000,
            salary_max=70000,
            tech_stack=["React", "TypeScript"],
            summary="Design system work.",
        )
    )["application_id"]
    ids["initech"] = (
        await ingest(
            client,
            company="Initech",
            title="Platform Engineer",
            country="DE",
            remote_type="onsite",
            salary_min=None,
            salary_max=None,
            tech_stack=["Go", "Kubernetes", "Python"],
            summary="100% onsite_in Berlin",
        )
    )["application_id"]
    await client.patch(
        f"/api/applications/{ids['globex']}/status",
        json={"status": "rejected", "event_type": "rejection_detected"},
        headers=AGENT,
    )
    await client.patch(f"/api/applications/{ids['initech']}/status", json={"status": "interview"}, headers=AGENT)
    return ids


async def companies(client, **params) -> list[str]:
    response = await client.get("/api/applications", params=params)
    assert response.status_code == 200, response.text
    return sorted(item["opportunity"]["company"] for item in response.json()["items"])


async def test_filter_by_status_including_rejected(client, seeded):
    assert await companies(client, status="rejected") == ["Globex"]
    assert await companies(client, status=["rejected", "interview"]) == ["Globex", "Initech"]


async def test_filter_by_country_is_case_insensitive(client, seeded):
    assert await companies(client, country="CO") == ["Globex"]
    assert await companies(client, country="us,de") == ["Acme", "Initech"]


async def test_filter_by_remote_type(client, seeded):
    assert await companies(client, remote_type=["remote", "hybrid"]) == ["Acme", "Globex"]


async def test_filter_by_tech_stack_requires_every_tag(client, seeded):
    assert await companies(client, tech_stack="python") == ["Acme", "Initech"]
    assert await companies(client, tech_stack=["Python", "go"]) == ["Initech"]
    assert await companies(client, tech_stack="rust") == []


async def test_filter_by_min_salary_excludes_unknown(client, seeded):
    assert await companies(client, min_salary=100000) == ["Acme"]
    assert await companies(client, min_salary=60000) == ["Acme", "Globex"]


async def test_search_query_escapes_wildcards(client, seeded):
    assert await companies(client, q="design") == ["Globex"]
    assert await companies(client, q="100%") == ["Initech"]
    assert await companies(client, q="onsite_in") == ["Initech"]
    assert await companies(client, q="%") == ["Initech"]


async def test_filters_combine(client, seeded):
    assert await companies(client, tech_stack="python", remote_type="onsite", status="interview") == ["Initech"]
    assert await companies(client, tech_stack="python", country="CO") == []


async def test_sort_and_pagination(client, seeded):
    response = (await client.get("/api/applications", params={"sort": "salary", "order": "desc", "limit": 2})).json()
    assert response["total"] == 3
    assert [i["opportunity"]["company"] for i in response["items"]] == ["Acme", "Globex"]  # unknown salary last


async def test_stats_ignore_status_filter_but_keep_others(client, seeded):
    stats = (await client.get("/api/applications/stats", params={"status": "rejected"})).json()
    assert stats["total"] == 3
    assert stats["active"] == 2
    assert stats["by_status"]["rejected"] == 1
    assert stats["by_status"]["interview"] == 1
    assert stats["by_status"]["offer"] == 0
    narrowed = (await client.get("/api/applications/stats", params={"tech_stack": "python"})).json()
    assert narrowed["total"] == 2 and narrowed["by_status"]["rejected"] == 0


async def test_invalid_status_filter_is_rejected(client, seeded):
    assert (await client.get("/api/applications", params={"status": "ghosted"})).status_code == 422
