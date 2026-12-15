from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.enums import ApplicationStatus, RemoteType
from app.schemas.common import Country, Currency, Tags


class OpportunityIn(BaseModel):
    source: str = Field(min_length=1, max_length=100, examples=["linkedin-alert"])
    title: str = Field(min_length=1, max_length=300)
    company: str = Field(min_length=1, max_length=200)
    country: Country = Field(default=None, max_length=100, description="ISO 3166 alpha-2 code when known, e.g. US, CO")
    remote_type: RemoteType = RemoteType.unknown
    salary_min: int | None = Field(default=None, ge=0, description="Yearly amount")
    salary_max: int | None = Field(default=None, ge=0, description="Yearly amount")
    currency: Currency = Field(default=None, max_length=3)
    tech_stack: Tags = Field(default_factory=list)
    job_url: str | None = Field(default=None, max_length=2000)
    dedupe_key: str | None = Field(
        default=None,
        max_length=500,
        description="Optional. Defaults to normalized company|title|country so cross-posted jobs merge.",
    )
    summary: str | None = None

    @model_validator(mode="after")
    def salary_range(self) -> "OpportunityIn":
        if self.salary_min is not None and self.salary_max is not None and self.salary_min > self.salary_max:
            raise ValueError("salary_min must be <= salary_max")
        return self


class OpportunityOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    source: str
    title: str
    company: str
    country: str | None
    remote_type: RemoteType
    salary_min: int | None
    salary_max: int | None
    currency: str | None
    tech_stack: list[str]
    job_url: str | None
    dedupe_key: str
    summary: str | None
    created_at: datetime


class OpportunityWithStatus(OpportunityOut):
    application_id: int | None = None
    application_status: ApplicationStatus | None = None


class IngestResult(BaseModel):
    created: bool = Field(description="False when the opportunity already existed (deduplicated)")
    opportunity: OpportunityOut
    application_id: int
    application_status: ApplicationStatus
