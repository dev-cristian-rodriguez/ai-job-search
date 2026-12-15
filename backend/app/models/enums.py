from enum import StrEnum


class RemoteType(StrEnum):
    remote = "remote"
    hybrid = "hybrid"
    onsite = "onsite"
    unknown = "unknown"


class ApplicationStatus(StrEnum):
    discovered = "discovered"
    tailoring = "tailoring"
    applied = "applied"
    screening = "screening"
    interview = "interview"
    offer = "offer"
    rejected = "rejected"
    archived = "archived"


# Still in play: what the dashboard counts as "Active".
ACTIVE_STATUSES = (
    ApplicationStatus.discovered,
    ApplicationStatus.tailoring,
    ApplicationStatus.applied,
    ApplicationStatus.screening,
    ApplicationStatus.interview,
)


class EventType(StrEnum):
    opportunity_created = "opportunity_created"
    resume_tailored = "resume_tailored"
    email_drafted = "email_drafted"
    email_sent = "email_sent"
    reply_detected = "reply_detected"
    status_changed = "status_changed"
    rejection_detected = "rejection_detected"
    note = "note"


# Written by the server itself (ingest, status changes, resumes), never through POST /events.
SYSTEM_EVENT_TYPES = (
    EventType.opportunity_created,
    EventType.status_changed,
    EventType.rejection_detected,
)
