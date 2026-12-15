import type { ApplicationStatus, EventType, RemoteType } from '../types/api'

export const STATUS_LABEL: Record<ApplicationStatus, string> = {
  discovered: 'Discovered',
  tailoring: 'Tailoring',
  applied: 'Applied',
  screening: 'Screening',
  interview: 'Interview',
  offer: 'Offer',
  rejected: 'Rejected',
  archived: 'Archived',
}

/** Badge classes (text + background + ring) and a solid color for bars/dots. */
export const STATUS_STYLE: Record<ApplicationStatus, { badge: string; solid: string }> = {
  discovered: { badge: 'bg-sky-50 text-sky-700 ring-sky-600/20', solid: 'bg-sky-400' },
  tailoring: { badge: 'bg-violet-50 text-violet-700 ring-violet-600/20', solid: 'bg-violet-400' },
  applied: { badge: 'bg-indigo-50 text-indigo-700 ring-indigo-600/20', solid: 'bg-indigo-500' },
  screening: { badge: 'bg-amber-50 text-amber-800 ring-amber-600/20', solid: 'bg-amber-400' },
  interview: { badge: 'bg-orange-50 text-orange-700 ring-orange-600/20', solid: 'bg-orange-500' },
  offer: { badge: 'bg-emerald-50 text-emerald-700 ring-emerald-600/20', solid: 'bg-emerald-500' },
  rejected: { badge: 'bg-rose-50 text-rose-700 ring-rose-600/20', solid: 'bg-rose-500' },
  archived: { badge: 'bg-slate-100 text-slate-600 ring-slate-500/20', solid: 'bg-slate-400' },
}

export const REMOTE_LABEL: Record<RemoteType, string> = {
  remote: 'Remote',
  hybrid: 'Hybrid',
  onsite: 'On-site',
  unknown: 'Unknown',
}

export const EVENT_META: Record<EventType, { label: string; icon: string; tone: string }> = {
  opportunity_created: { label: 'Opportunity found', icon: '✦', tone: 'bg-sky-100 text-sky-700' },
  resume_tailored: { label: 'Resume tailored', icon: '✎', tone: 'bg-violet-100 text-violet-700' },
  email_drafted: { label: 'Email drafted', icon: '✉', tone: 'bg-slate-100 text-slate-700' },
  email_sent: { label: 'Email sent', icon: '➤', tone: 'bg-indigo-100 text-indigo-700' },
  reply_detected: { label: 'Reply detected', icon: '↩', tone: 'bg-amber-100 text-amber-800' },
  status_changed: { label: 'Status changed', icon: '⇄', tone: 'bg-emerald-100 text-emerald-700' },
  rejection_detected: { label: 'Rejection detected', icon: '✕', tone: 'bg-rose-100 text-rose-700' },
  note: { label: 'Note', icon: '•', tone: 'bg-slate-100 text-slate-600' },
}
