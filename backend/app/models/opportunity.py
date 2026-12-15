from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, JSONList, UTCDateTime, str_enum, utcnow
from app.models.enums import RemoteType

if TYPE_CHECKING:
    from app.models.application import Application


class Opportunity(Base):
    __tablename__ = "opportunities"
    # GIN makes `tech_stack @> '["python"]'` fast on PostgreSQL; elsewhere it is a plain index.
    __table_args__ = (Index("ix_opportunities_tech_stack_gin", "tech_stack", postgresql_using="gin"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source: Mapped[str] = mapped_column(String(100))
    title: Mapped[str] = mapped_column(String(300))
    company: Mapped[str] = mapped_column(String(200), index=True)
    country: Mapped[str | None] = mapped_column(String(100), index=True)
    remote_type: Mapped[RemoteType] = mapped_column(
        str_enum(RemoteType, "remote_type"), default=RemoteType.unknown, index=True
    )
    salary_min: Mapped[int | None] = mapped_column(Integer)
    salary_max: Mapped[int | None] = mapped_column(Integer)
    currency: Mapped[str | None] = mapped_column(String(3))
    tech_stack: Mapped[list[str]] = mapped_column(JSONList, default=list)
    job_url: Mapped[str | None] = mapped_column(String(2000))
    dedupe_key: Mapped[str] = mapped_column(String(500), unique=True)
    summary: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)

    application: Mapped["Application | None"] = relationship(back_populates="opportunity", uselist=False)
