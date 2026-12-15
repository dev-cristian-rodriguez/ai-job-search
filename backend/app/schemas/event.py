from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import ApplicationStatus, EventType

# What the agent can log by itself. Status events go through PATCH /status.
LoggableEvent = Literal["email_drafted", "email_sent", "reply_detected", "resume_tailored", "note"]


class EventIn(BaseModel):
    event_type: LoggableEvent
    summary: str = Field(min_length=1, max_length=4000)
    email_reference: str | None = Field(
        default=None,
        max_length=500,
        description="Message-ID or provider id. Same (application, type, reference) twice answers 409.",
    )
    actor: str = Field(default="hermes", max_length=50)


class EventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    application_id: int
    event_type: EventType
    from_status: ApplicationStatus | None
    to_status: ApplicationStatus | None
    summary: str | None
    email_reference: str | None
    actor: str
    created_at: datetime
