"""Facet filters shared by the application list, the opportunity list and the stats."""

from dataclasses import dataclass, field

from sqlalchemy import ColumnElement, and_, column, exists, func, literal, or_, select, type_coerce
from sqlalchemy.dialects.postgresql import JSONB

from app.models import Application, ApplicationStatus, Opportunity, RemoteType


@dataclass
class Facets:
    status: list[ApplicationStatus] = field(default_factory=list)
    country: list[str] = field(default_factory=list)
    remote_type: list[RemoteType] = field(default_factory=list)
    tech_stack: list[str] = field(default_factory=list)
    min_salary: int | None = None
    q: str | None = None


def _has_tag(tag: str, dialect: str) -> ColumnElement[bool]:
    if dialect == "postgresql":
        return type_coerce(Opportunity.tech_stack, JSONB).contains([tag])
    # SQLite (tests): json_each over the array.
    items = func.json_each(Opportunity.tech_stack).table_valued("value")
    return exists(select(literal(1)).select_from(items).where(column("value") == tag))


def _escape_like(text: str) -> str:
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def opportunity_conditions(facets: Facets, dialect: str) -> list[ColumnElement[bool]]:
    conditions: list[ColumnElement[bool]] = []
    if facets.country:
        conditions.append(func.lower(Opportunity.country).in_([c.strip().lower() for c in facets.country]))
    if facets.remote_type:
        conditions.append(Opportunity.remote_type.in_(facets.remote_type))
    # Every selected tag must be present (facets narrow down).
    for tag in {t.strip().lower() for t in facets.tech_stack if t.strip()}:
        conditions.append(_has_tag(tag, dialect))
    if facets.min_salary is not None:
        # The top of the range must reach the floor; unknown salaries are left out while this filter is on.
        conditions.append(func.coalesce(Opportunity.salary_max, Opportunity.salary_min) >= facets.min_salary)
    if facets.q and facets.q.strip():
        pattern = f"%{_escape_like(facets.q.strip())}%"
        conditions.append(
            or_(
                Opportunity.title.ilike(pattern, escape="\\"),
                Opportunity.company.ilike(pattern, escape="\\"),
                Opportunity.summary.ilike(pattern, escape="\\"),
            )
        )
    return conditions


def application_conditions(facets: Facets, dialect: str, *, include_status: bool = True) -> ColumnElement[bool]:
    conditions = opportunity_conditions(facets, dialect)
    if include_status and facets.status:
        conditions.append(Application.status.in_(facets.status))
    return and_(True, *conditions)
