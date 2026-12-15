"""Tests run on a throwaway SQLite file by default. To run them on PostgreSQL instead:

    TEST_DATABASE_URL=postgresql+asyncpg://jobhunter:jobhunter@localhost:5432/jobhunter_test pytest

(the tables in that database are dropped and recreated for every test).
"""

import os
from collections.abc import AsyncIterator

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import Settings, get_settings
from app.core.db import get_session
from app.main import create_app
from app.models import Base

AGENT_KEY = "test-agent-key"
AGENT = {"X-Agent-Key": AGENT_KEY}


@pytest.fixture
def database_url(tmp_path) -> str:
    return os.environ.get("TEST_DATABASE_URL") or f"sqlite+aiosqlite:///{tmp_path / 'test.db'}"


@pytest.fixture
def settings(database_url) -> Settings:
    return Settings(database_url=database_url, agent_api_key=AGENT_KEY, view_api_key="", _env_file=None)


@pytest.fixture
async def sessionmaker(database_url) -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    engine = create_async_engine(database_url)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield async_sessionmaker(engine, expire_on_commit=False)
    await engine.dispose()


@pytest.fixture
async def client(settings, sessionmaker) -> AsyncIterator[AsyncClient]:
    app = create_app()

    async def session_override() -> AsyncIterator[AsyncSession]:
        async with sessionmaker() as session:
            yield session

    app.dependency_overrides[get_session] = session_override
    app.dependency_overrides[get_settings] = lambda: settings
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c


def opportunity(**overrides) -> dict:
    data = {
        "source": "linkedin-alert",
        "title": "Senior Backend Engineer",
        "company": "Acme",
        "country": "US",
        "remote_type": "remote",
        "salary_min": 120000,
        "salary_max": 150000,
        "currency": "USD",
        "tech_stack": ["Python", "FastAPI", "PostgreSQL"],
        "job_url": "https://jobs.example.com/acme/123",
        "summary": "Build APIs for the payments team.",
    }
    data.update(overrides)
    return data


async def ingest(client: AsyncClient, **overrides) -> dict:
    response = await client.post("/api/ingest/opportunities", json=opportunity(**overrides), headers=AGENT)
    assert response.status_code in (200, 201), response.text
    return response.json()
