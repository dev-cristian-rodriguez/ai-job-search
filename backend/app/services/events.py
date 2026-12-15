from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Application, ApplicationEvent, ApplicationStatus, EventType
from app.models.base import utcnow


class DuplicateEvent(Exception):
    """The same (application, event type, email reference) was already logged: the agent already did this."""

    def __init__(self, existing: ApplicationEvent):
        super().__init__(f"event {existing.id} already records this")
        self.existing = existing


async def find_duplicate(
    session: AsyncSession, application_id: int, event_type: EventType, email_reference: str | None
) -> ApplicationEvent | None:
    if not email_reference:
        return None
    return await session.scalar(
        select(ApplicationEvent).where(
            ApplicationEvent.application_id == application_id,
            ApplicationEvent.event_type == event_type,
            ApplicationEvent.email_reference == email_reference,
        )
    )


async def log_event(
    session: AsyncSession,
    application: Application,
    event_type: EventType,
    *,
    summary: str | None = None,
    email_reference: str | None = None,
    from_status: ApplicationStatus | None = None,
    to_status: ApplicationStatus | None = None,
    actor: str = "hermes",
) -> ApplicationEvent:
    """Append an event and touch the application. Does not commit."""
    existing = await find_duplicate(session, application.id, event_type, email_reference)
    if existing is not None:
        raise DuplicateEvent(existing)
    event = ApplicationEvent(
        application_id=application.id,
        event_type=event_type,
        from_status=from_status,
        to_status=to_status,
        summary=summary,
        email_reference=email_reference,
        actor=actor,
        created_at=utcnow(),
    )
    session.add(event)
    application.updated_at = event.created_at
    await session.flush()
    return event
