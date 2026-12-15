from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Response, status
from sqlalchemy import and_, select

from app.api.deps import FacetsDep, Session, dialect_of
from app.core.auth import AgentAuth, ReaderAuth
from app.models import Application, Opportunity
from app.schemas.opportunity import IngestResult, OpportunityIn, OpportunityOut, OpportunityWithStatus
from app.services.filters import opportunity_conditions
from app.services.ingest import ingest_opportunity

router = APIRouter(prefix="/api", tags=["opportunities"])


@router.post(
    "/ingest/opportunities",
    response_model=IngestResult,
    status_code=status.HTTP_201_CREATED,
    dependencies=[AgentAuth],
    responses={200: {"description": "Already known (deduplicated); gaps filled in"}},
)
async def ingest(data: OpportunityIn, session: Session, response: Response) -> IngestResult:
    created, opportunity, application = await ingest_opportunity(session, data)
    if not created:
        response.status_code = status.HTTP_200_OK
    return IngestResult(
        created=created,
        opportunity=OpportunityOut.model_validate(opportunity),
        application_id=application.id,
        application_status=application.status,
    )


@router.get("/opportunities", response_model=list[OpportunityWithStatus], dependencies=[ReaderAuth])
async def list_opportunities(
    session: Session,
    filters: FacetsDep,
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[OpportunityWithStatus]:
    conditions = opportunity_conditions(filters, dialect_of(session))
    if filters.status:
        conditions.append(Application.status.in_(filters.status))
    rows = await session.execute(
        select(Opportunity, Application.id, Application.status)
        .outerjoin(Application, Application.opportunity_id == Opportunity.id)
        .where(and_(True, *conditions))
        .order_by(Opportunity.created_at.desc(), Opportunity.id.desc())
        .limit(limit)
        .offset(offset)
    )
    return [
        OpportunityWithStatus(
            **OpportunityOut.model_validate(opp).model_dump(), application_id=app_id, application_status=app_status
        )
        for opp, app_id, app_status in rows.all()
    ]


@router.get("/opportunities/{opportunity_id}", response_model=OpportunityOut, dependencies=[ReaderAuth])
async def get_opportunity(opportunity_id: int, session: Session) -> Opportunity:
    opportunity = await session.get(Opportunity, opportunity_id)
    if opportunity is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Opportunity not found")
    return opportunity
