from typing import Annotated

from fastapi import APIRouter, Query
from sqlalchemy import select

from app.api.deps import Session
from app.core.auth import ReaderAuth
from app.models import ApplicationEvent, EventType
from app.schemas.event import EventOut

router = APIRouter(prefix="/api/events", tags=["events"])


@router.get("", response_model=list[EventOut], dependencies=[ReaderAuth])
async def search_events(
    session: Session,
    email_reference: Annotated[str | None, Query(max_length=500, description="Was this email already handled?")] = None,
    application_id: int | None = None,
    event_type: EventType | None = None,
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
) -> list[ApplicationEvent]:
    stmt = select(ApplicationEvent).order_by(ApplicationEvent.id.desc()).limit(limit)
    if email_reference:
        stmt = stmt.where(ApplicationEvent.email_reference == email_reference)
    if application_id is not None:
        stmt = stmt.where(ApplicationEvent.application_id == application_id)
    if event_type is not None:
        stmt = stmt.where(ApplicationEvent.event_type == event_type)
    return list(await session.scalars(stmt))
