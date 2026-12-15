from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, UTCDateTime, str_enum, utcnow
from app.models.enums import ApplicationStatus, EventType

if TYPE_CHECKING:
    from app.models.application import Application


class ApplicationEvent(Base):
    """Append-only audit trail. Rows are only ever inserted."""

    __tablename__ = "application_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    application_id: Mapped[int] = mapped_column(ForeignKey("applications.id", ondelete="CASCADE"), index=True)
    event_type: Mapped[EventType] = mapped_column(str_enum(EventType, "event_type"))
    from_status: Mapped[ApplicationStatus | None] = mapped_column(str_enum(ApplicationStatus, "event_from_status"))
    to_status: Mapped[ApplicationStatus | None] = mapped_column(str_enum(ApplicationStatus, "event_to_status"))
    summary: Mapped[str | None] = mapped_column(Text)
    email_reference: Mapped[str | None] = mapped_column(String(500), index=True)
    actor: Mapped[str] = mapped_column(String(50), default="hermes")
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)

    application: Mapped["Application"] = relationship(back_populates="events")
