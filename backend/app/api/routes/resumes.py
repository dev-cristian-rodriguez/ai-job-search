from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app.api.deps import Session
from app.core.auth import AgentAuth, ReaderAuth
from app.models import Application, EventType, Opportunity, Resume
from app.models.base import utcnow
from app.schemas.resume import ResumeBrief, ResumeIn, ResumeOut
from app.services.events import log_event

router = APIRouter(prefix="/api/resumes", tags=["resumes"])


@router.post("", response_model=ResumeOut, status_code=status.HTTP_201_CREATED, dependencies=[AgentAuth])
async def create_resume(data: ResumeIn, session: Session) -> Resume:
    application = None
    opportunity_id = data.opportunity_id
    if data.application_id is not None:
        application = await session.get(Application, data.application_id)
        if application is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Application not found")
        if opportunity_id is not None and opportunity_id != application.opportunity_id:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "opportunity_id does not match the application")
        opportunity_id = application.opportunity_id
    elif opportunity_id is not None and await session.get(Opportunity, opportunity_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Opportunity not found")

    resume = Resume(
        opportunity_id=opportunity_id,
        title=data.title,
        content_markdown=data.content_markdown,
        tailoring_notes=data.tailoring_notes,
        created_at=utcnow(),
    )
    session.add(resume)
    await session.flush()
    if application is not None:
        application.resume_id = resume.id
        await log_event(
            session,
            application,
            EventType.resume_tailored,
            summary=f"Resume v{resume.id} “{resume.title}”" + (f": {data.tailoring_notes}" if data.tailoring_notes else ""),
        )
    await session.commit()
    return resume


@router.get("", response_model=list[ResumeBrief], dependencies=[ReaderAuth])
async def list_resumes(session: Session, opportunity_id: int | None = None, base: bool = False) -> list[Resume]:
    """`?base=true` lists the resumes not tied to an opportunity (the base versions)."""
    stmt = select(Resume).order_by(Resume.id.desc()).limit(200)
    if base:
        stmt = stmt.where(Resume.opportunity_id.is_(None))
    elif opportunity_id is not None:
        stmt = stmt.where(Resume.opportunity_id == opportunity_id)
    return list(await session.scalars(stmt))


@router.get("/{resume_id}", response_model=ResumeOut, dependencies=[ReaderAuth])
async def get_resume(resume_id: int, session: Session) -> Resume:
    resume = await session.get(Resume, resume_id)
    if resume is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Resume not found")
    return resume
