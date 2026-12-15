from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import Currency, Tags


class ProfileIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    email: str = Field(min_length=3, max_length=320)
    target_countries: list[str] = Field(default_factory=list)
    remote_only: bool = False
    min_salary: int | None = Field(default=None, ge=0)
    currency: Currency = "USD"
    preferred_stack: Tags = Field(default_factory=list)


class ProfileOut(ProfileIn):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
