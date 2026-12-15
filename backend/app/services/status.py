from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Application, ApplicationEvent, ApplicationStatus, EventType
from app.services.events import log_event


class SameStatus(Exception):
    pass


async def change_status(
    session: AsyncSession,
    application: Application,
    new_status: ApplicationStatus,
    *,
    event_type: EventType = EventType.status_changed,
    summary: str | None = None,
    email_reference: str | None = None,
    actor: str = "hermes",
) -> ApplicationEvent:
    """Any status can move to any other one (a recruiter can re-open a rejected application), but every move is
    recorded, and moving to the status it already has is refused so the timeline never gets empty entries.
    Raises SameStatus or DuplicateEvent. Does not commit."""
    old_status = application.status
    if new_status == old_status:
        raise SameStatus(f"application {application.id} is already {old_status.value}")
    event = await log_event(
        session,
        application,
        event_type,
        summary=summary or f"{old_status.value} → {new_status.value}",
        email_reference=email_reference,
        from_status=old_status,
        to_status=new_status,
        actor=actor,
    )
    application.status = new_status
    if new_status == ApplicationStatus.applied and application.applied_at is None:
        application.applied_at = event.created_at
    await session.flush()
    return event
