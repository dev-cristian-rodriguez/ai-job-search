from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ResumeIn(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    content_markdown: str = Field(min_length=1)
    tailoring_notes: str | None = None
    opportunity_id: int | None = None
    application_id: int | None = Field(
        default=None,
        description="Links the resume to this application and logs a resume_tailored event",
    )


class ResumeBrief(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    opportunity_id: int | None
    created_at: datetime


class ResumeOut(ResumeBrief):
    content_markdown: str
    tailoring_notes: str | None
