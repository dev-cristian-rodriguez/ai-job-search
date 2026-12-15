from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.enums import ApplicationStatus
from app.schemas.event import EventOut
from app.schemas.opportunity import OpportunityOut
from app.schemas.resume import ResumeBrief, ResumeOut


class ApplicationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: ApplicationStatus
    applied_at: datetime | None
    created_at: datetime
    updated_at: datetime
    notes: str | None
    opportunity: OpportunityOut
    resume: ResumeBrief | None


class ApplicationList(BaseModel):
    items: list[ApplicationOut]
    total: int
    limit: int
    offset: int


class ApplicationDetail(ApplicationOut):
    events: list[EventOut]
    resumes: list[ResumeOut] = Field(description="Every resume version for this opportunity, newest first")


class StatusChange(BaseModel):
    status: ApplicationStatus
    event_type: Literal["status_changed", "rejection_detected"] = "status_changed"
    summary: str | None = Field(default=None, max_length=4000)
    email_reference: str | None = Field(default=None, max_length=500)
    actor: str = Field(default="hermes", max_length=50)

    @model_validator(mode="after")
    def rejection_needs_rejected(self) -> "StatusChange":
        if self.event_type == "rejection_detected" and self.status != ApplicationStatus.rejected:
            raise ValueError("event_type rejection_detected requires status rejected")
        return self


class StatusResult(BaseModel):
    application: ApplicationOut
    event: EventOut


class ApplicationStats(BaseModel):
    total: int
    active: int
    by_status: dict[ApplicationStatus, int]
