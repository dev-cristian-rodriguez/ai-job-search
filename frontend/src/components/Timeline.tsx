import { dateTime, relativeTime } from '../lib/format'
import { EVENT_META } from '../lib/status'
import type { ApplicationEvent } from '../types/api'
import { StatusBadge } from './StatusBadge'

/** Append-only audit trail, oldest first, exactly as recorded. */
export function Timeline({ events }: { events: ApplicationEvent[] }) {
  if (events.length === 0) return <p className="text-sm text-slate-500">No events recorded.</p>
  return (
    <ol className="relative space-y-4 border-l border-slate-200 pl-6">
      {events.map((event) => {
        const meta = EVENT_META[event.event_type]
        return (
          <li key={event.id} className="relative">
            <span
              className={`absolute -left-[35px] flex size-6 items-center justify-center rounded-full text-xs ring-4 ring-white ${meta.tone}`}
              aria-hidden
            >
              {meta.icon}
            </span>
            <div className="flex flex-wrap items-center gap-x-2 gap-y-1">
              <span className="text-sm font-medium text-slate-900">{meta.label}</span>
              {event.from_status && event.to_status && (
                <span className="inline-flex items-center gap-1">
                  <StatusBadge status={event.from_status} size="sm" />
                  <span className="text-slate-400">→</span>
                  <StatusBadge status={event.to_status} size="sm" />
                </span>
              )}
              {!event.from_status && event.to_status && <StatusBadge status={event.to_status} size="sm" />}
            </div>
            {event.summary && <p className="mt-1 text-sm whitespace-pre-line text-slate-700">{event.summary}</p>}
            <div className="mt-1 flex flex-wrap gap-x-3 text-xs text-slate-400">
              <time dateTime={event.created_at} title={dateTime(event.created_at)}>
                {relativeTime(event.created_at)}
              </time>
              <span>by {event.actor}</span>
              {event.email_reference && (
                <span className="truncate font-mono" title={event.email_reference}>
                  {event.email_reference}
                </span>
              )}
            </div>
          </li>
        )
      })}
    </ol>
  )
}
