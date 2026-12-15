from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Application, ApplicationStatus, EventType, Opportunity
from app.models.base import utcnow
from app.schemas.opportunity import OpportunityIn
from app.services.dedupe import compute_dedupe_key
from app.services.events import log_event

# Filled on a duplicate only when the stored value is empty: the first sighting wins, later ones fill gaps.
_FILLABLE = ("country", "salary_min", "salary_max", "currency", "job_url", "summary")


async def ingest_opportunity(session: AsyncSession, data: OpportunityIn) -> tuple[bool, Opportunity, Application]:
    """Create the opportunity, its `discovered` application and an `opportunity_created` event, or merge into the
    existing one with the same dedupe key. Commits."""
    key = data.dedupe_key or compute_dedupe_key(data.company, data.title, data.country)
    opportunity = await session.scalar(select(Opportunity).where(Opportunity.dedupe_key == key))

    if opportunity is not None:
        for name in _FILLABLE:
            if getattr(opportunity, name) is None and getattr(data, name) is not None:
                setattr(opportunity, name, getattr(data, name))
        if opportunity.remote_type.value == "unknown" and data.remote_type.value != "unknown":
            opportunity.remote_type = data.remote_type
        merged = list(opportunity.tech_stack or [])
        merged += [tag for tag in data.tech_stack if tag not in merged]
        if merged != opportunity.tech_stack:
            opportunity.tech_stack = merged
        application = await session.scalar(select(Application).where(Application.opportunity_id == opportunity.id))
        created = False
    else:
        opportunity = Opportunity(
            **data.model_dump(exclude={"dedupe_key"}), dedupe_key=key, created_at=utcnow()
        )
        session.add(opportunity)
        await session.flush()
        application = None
        created = True

    if application is None:
        now = utcnow()
        application = Application(
            opportunity_id=opportunity.id, status=ApplicationStatus.discovered, created_at=now, updated_at=now
        )
        session.add(application)
        await session.flush()
        await log_event(
            session,
            application,
            EventType.opportunity_created,
            summary=f"{opportunity.title} at {opportunity.company} (via {opportunity.source})",
            to_status=ApplicationStatus.discovered,
        )

    await session.commit()
    return created, opportunity, application
