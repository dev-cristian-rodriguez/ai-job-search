// Mirrors backend/app/schemas. Keep in sync when the API changes.

export const STATUSES = [
  'discovered',
  'tailoring',
  'applied',
  'screening',
  'interview',
  'offer',
  'rejected',
  'archived',
] as const
export type ApplicationStatus = (typeof STATUSES)[number]

export const ACTIVE_STATUSES: ApplicationStatus[] = ['discovered', 'tailoring', 'applied', 'screening', 'interview']

export const REMOTE_TYPES = ['remote', 'hybrid', 'onsite', 'unknown'] as const
export type RemoteType = (typeof REMOTE_TYPES)[number]

export type EventType =
  | 'opportunity_created'
  | 'resume_tailored'
  | 'email_drafted'
  | 'email_sent'
  | 'reply_detected'
  | 'status_changed'
  | 'rejection_detected'
  | 'note'

export interface Opportunity {
  id: number
  source: string
  title: string
  company: string
  country: string | null
  remote_type: RemoteType
  salary_min: number | null
  salary_max: number | null
  currency: string | null
  tech_stack: string[]
  job_url: string | null
  dedupe_key: string
  summary: string | null
  created_at: string
}

export interface ResumeBrief {
  id: number
  title: string
  opportunity_id: number | null
  created_at: string
}

export interface Resume extends ResumeBrief {
  content_markdown: string
  tailoring_notes: string | null
}

export interface Application {
  id: number
  status: ApplicationStatus
  applied_at: string | null
  created_at: string
  updated_at: string
  notes: string | null
  opportunity: Opportunity
  resume: ResumeBrief | null
}

export interface ApplicationEvent {
  id: number
  application_id: number
  event_type: EventType
  from_status: ApplicationStatus | null
  to_status: ApplicationStatus | null
  summary: string | null
  email_reference: string | null
  actor: string
  created_at: string
}

export interface ApplicationDetail extends Application {
  events: ApplicationEvent[]
  resumes: Resume[]
}

export interface ApplicationList {
  items: Application[]
  total: number
  limit: number
  offset: number
}

export interface ApplicationStats {
  total: number
  active: number
  by_status: Record<ApplicationStatus, number>
}

export type SortKey = 'updated_at' | 'created_at' | 'applied_at' | 'company' | 'salary'
export type SortOrder = 'asc' | 'desc'
