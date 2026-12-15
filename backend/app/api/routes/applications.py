from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import contains_eager, raiseload, selectinload

from app.api.deps import FacetsDep, Session, dialect_of
from app.core.auth import AgentAuth, ReaderAuth
from app.models import Application, ApplicationStatus, EventType, Opportunity, Resume
from app.models.enums import ACTIVE_STATUSES
from app.schemas.application import (
    ApplicationDetail,
    ApplicationList,
    ApplicationOut,
    ApplicationStats,
    StatusChange,
    StatusResult,
)
from app.schemas.event import EventIn, EventOut
from app.schemas.resume import ResumeOut
from app.services.events import DuplicateEvent, log_event
from app.services.filters import application_conditions
from app.services.status import SameStatus, change_status

router = APIRouter(prefix="/api/applications", tags=["applications"])

_SORTS = {
    "updated_at": Application.updated_at,
    "created_at": Application.created_at,
    "applied_at": Application.applied_at,
    "company": Opportunity.company,
    "salary": func.coalesce(Opportunity.salary_max, Opportunity.salary_min),
}


def _conflict(exc: DuplicateEvent) -> HTTPException:
    return HTTPException(
        status.HTTP_409_CONFLICT,
        {"message": "Already recorded for this email reference", "event_id": exc.existing.id},
    )


async def _load(session: Session, application_id: int) -> Application:
    application = await session.get(Application, application_id)
    if application is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Application not found")
    return application


@router.get("", response_model=ApplicationList, dependencies=[ReaderAuth])
async def list_applications(
    session: Session,
    filters: FacetsDep,
    sort: Literal["updated_at", "created_at", "applied_at", "company", "salary"] = "updated_at",
    order: Literal["asc", "desc"] = "desc",
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> ApplicationList:
    where = application_conditions(filters, dialect_of(session))
    total = await session.scalar(
        select(func.count()).select_from(Application).join(Application.opportunity).where(where)
    )
    key = _SORTS[sort]
    ordering = key.desc().nulls_last() if order == "desc" else key.asc().nulls_last()
    rows = await session.scalars(
        select(Application)
        .join(Application.opportunity)
        .options(contains_eager(Application.opportunity), raiseload(Application.events))
        .where(where)
        .order_by(ordering, Application.id.desc())
        .limit(limit)
        .offset(offset)
    )
    return ApplicationList(
        items=[ApplicationOut.model_validate(a) for a in rows.unique()], total=total or 0, limit=limit, offset=offset
    )


@router.get("/stats", response_model=ApplicationStats, dependencies=[ReaderAuth])
async def application_stats(session: Session, filters: FacetsDep) -> ApplicationStats:
    """Counts per status for the KPI cards. Uses every filter except status, so the cards show the whole funnel."""
    where = application_conditions(filters, dialect_of(session), include_status=False)
    rows = await session.execute(
        select(Application.status, func.count())
        .select_from(Application)
        .join(Application.opportunity)
        .where(where)
        .group_by(Application.status)
    )
    by_status = {s: 0 for s in ApplicationStatus}
    for app_status, count in rows.all():
        by_status[ApplicationStatus(app_status)] = count
    return ApplicationStats(
        total=sum(by_status.values()),
        active=sum(by_status[s] for s in ACTIVE_STATUSES),
        by_status=by_status,
    )


@router.get("/{application_id}", response_model=ApplicationDetail, dependencies=[ReaderAuth])
async def get_application(application_id: int, session: Session) -> ApplicationDetail:
    application = await session.scalar(
        select(Application)
        .where(Application.id == application_id)
        .options(selectinload(Application.events))
        .execution_options(populate_existing=True)
    )
    if application is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Application not found")
    resumes = list(
        await session.scalars(
            select(Resume).where(Resume.opportunity_id == application.opportunity_id).order_by(Resume.id.desc())
        )
    )
    if application.resume is not None and all(r.id != application.resume.id for r in resumes):
        resumes.insert(0, application.resume)
    base = ApplicationOut.model_validate(application).model_dump()
    return ApplicationDetail(
        **base,
        events=[EventOut.model_validate(e) for e in application.events],
        resumes=[ResumeOut.model_validate(r) for r in resumes],
    )


@router.patch(
    "/{application_id}/status",
    response_model=StatusResult,
    dependencies=[AgentAuth],
    responses={409: {"description": "Already in that status, or this email reference was already applied"}},
)
async def update_status(application_id: int, change: StatusChange, session: Session) -> StatusResult:
    application = await _load(session, application_id)
    try:
        event = await change_status(
            session,
            application,
            change.status,
            event_type=EventType(change.event_type),
            summary=change.summary,
            email_reference=change.email_reference,
            actor=change.actor,
        )
    except SameStatus as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, {"message": str(exc)}) from exc
    except DuplicateEvent as exc:
        raise _conflict(exc) from exc
    await session.commit()
    return StatusResult(application=ApplicationOut.model_validate(application), event=EventOut.model_validate(event))


@router.post(
    "/{application_id}/events",
    response_model=EventOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[AgentAuth],
    responses={409: {"description": "Same event type and email reference already logged"}},
)
async def add_event(application_id: int, data: EventIn, session: Session) -> EventOut:
    application = await _load(session, application_id)
    try:
        event = await log_event(
            session,
            application,
            EventType(data.event_type),
            summary=data.summary,
            email_reference=data.email_reference,
            actor=data.actor,
        )
    except DuplicateEvent as exc:
        raise _conflict(exc) from exc
    await session.commit()
    return EventOut.model_validate(event)
