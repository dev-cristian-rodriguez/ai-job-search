"""initial schema: users, opportunities, resumes, applications, application_events

Revision ID: 0001
Revises:
Create Date: 2026-12-15
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

from app.models.base import UTCDateTime

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

JSONList = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")

REMOTE_TYPES = ("remote", "hybrid", "onsite", "unknown")
STATUSES = ("discovered", "tailoring", "applied", "screening", "interview", "offer", "rejected", "archived")
EVENT_TYPES = (
    "opportunity_created",
    "resume_tailored",
    "email_drafted",
    "email_sent",
    "reply_detected",
    "status_changed",
    "rejection_detected",
    "note",
)


def _enum(values: tuple[str, ...], name: str) -> sa.Enum:
    return sa.Enum(*values, name=name, native_enum=False, create_constraint=True, length=32)


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("email", sa.String(320), nullable=False, unique=True),
        sa.Column("target_countries", JSONList, nullable=False),
        sa.Column("remote_only", sa.Boolean(), nullable=False),
        sa.Column("min_salary", sa.Integer(), nullable=True),
        sa.Column("currency", sa.String(3), nullable=False),
        sa.Column("preferred_stack", JSONList, nullable=False),
        sa.Column("created_at", UTCDateTime(), nullable=False, server_default=sa.func.now()),
    )

    op.create_table(
        "opportunities",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("source", sa.String(100), nullable=False),
        sa.Column("title", sa.String(300), nullable=False),
        sa.Column("company", sa.String(200), nullable=False),
        sa.Column("country", sa.String(100), nullable=True),
        sa.Column("remote_type", _enum(REMOTE_TYPES, "remote_type"), nullable=False),
        sa.Column("salary_min", sa.Integer(), nullable=True),
        sa.Column("salary_max", sa.Integer(), nullable=True),
        sa.Column("currency", sa.String(3), nullable=True),
        sa.Column("tech_stack", JSONList, nullable=False),
        sa.Column("job_url", sa.String(2000), nullable=True),
        sa.Column("dedupe_key", sa.String(500), nullable=False, unique=True),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("created_at", UTCDateTime(), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_opportunities_company", "opportunities", ["company"])
    op.create_index("ix_opportunities_country", "opportunities", ["country"])
    op.create_index("ix_opportunities_remote_type", "opportunities", ["remote_type"])
    op.create_index("ix_opportunities_tech_stack_gin", "opportunities", ["tech_stack"], postgresql_using="gin")

    op.create_table(
        "resumes",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "opportunity_id",
            sa.Integer(),
            sa.ForeignKey("opportunities.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("title", sa.String(300), nullable=False),
        sa.Column("content_markdown", sa.Text(), nullable=False),
        sa.Column("tailoring_notes", sa.Text(), nullable=True),
        sa.Column("created_at", UTCDateTime(), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_resumes_opportunity_id", "resumes", ["opportunity_id"])

    op.create_table(
        "applications",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("opportunity_id", sa.Integer(), sa.ForeignKey("opportunities.id"), nullable=False, unique=True),
        sa.Column("resume_id", sa.Integer(), sa.ForeignKey("resumes.id", ondelete="SET NULL"), nullable=True),
        sa.Column("status", _enum(STATUSES, "application_status"), nullable=False),
        sa.Column("applied_at", UTCDateTime(), nullable=True),
        sa.Column("created_at", UTCDateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", UTCDateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column("notes", sa.Text(), nullable=True),
    )
    op.create_index("ix_applications_status", "applications", ["status"])
    op.create_index("ix_applications_updated_at", "applications", ["updated_at"])

    op.create_table(
        "application_events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "application_id",
            sa.Integer(),
            sa.ForeignKey("applications.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("event_type", _enum(EVENT_TYPES, "event_type"), nullable=False),
        sa.Column("from_status", _enum(STATUSES, "event_from_status"), nullable=True),
        sa.Column("to_status", _enum(STATUSES, "event_to_status"), nullable=True),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("email_reference", sa.String(500), nullable=True),
        sa.Column("actor", sa.String(50), nullable=False, server_default="hermes"),
        sa.Column("created_at", UTCDateTime(), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_application_events_application_id", "application_events", ["application_id"])
    op.create_index("ix_application_events_email_reference", "application_events", ["email_reference"])


def downgrade() -> None:
    op.drop_table("application_events")
    op.drop_table("applications")
    op.drop_table("resumes")
    op.drop_table("opportunities")
    op.drop_table("users")
