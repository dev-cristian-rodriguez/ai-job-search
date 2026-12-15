from typing import Annotated

from fastapi import Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_session
from app.models import ApplicationStatus, RemoteType
from app.services.filters import Facets

Session = Annotated[AsyncSession, Depends(get_session)]


def dialect_of(session: AsyncSession) -> str:
    return session.get_bind().dialect.name


def facets(
    status: Annotated[list[ApplicationStatus] | None, Query(description="Repeatable: ?status=applied&status=rejected")] = None,
    country: Annotated[list[str] | None, Query(description="Repeatable, case-insensitive")] = None,
    remote_type: Annotated[list[RemoteType] | None, Query()] = None,
    tech_stack: Annotated[list[str] | None, Query(description="Repeatable; every tag must match")] = None,
    min_salary: Annotated[int | None, Query(ge=0, description="Top of the salary range must reach this")] = None,
    q: Annotated[str | None, Query(max_length=200, description="Search title, company and summary")] = None,
) -> Facets:
    # Also accept comma-separated values (?tech_stack=python,react).
    def split(values: list[str] | None) -> list[str]:
        return [part.strip() for v in values or [] for part in v.split(",") if part.strip()]

    return Facets(
        status=status or [],
        country=split(country),
        remote_type=remote_type or [],
        tech_stack=split(tech_stack),
        min_salary=min_salary,
        q=q,
    )


FacetsDep = Annotated[Facets, Depends(facets)]
