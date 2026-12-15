import { sameSet } from '../lib/filters'
import { STATUS_LABEL, STATUS_STYLE } from '../lib/status'
import { ACTIVE_STATUSES, STATUSES } from '../types/api'
import type { ApplicationStatus, ApplicationStats } from '../types/api'

interface Card {
  key: string
  label: string
  hint: string
  statuses: ApplicationStatus[]
  value: (s: ApplicationStats) => number
  accent: string
}

const CARDS: Card[] = [
  {
    key: 'active',
    label: 'Active',
    hint: 'Discovered → interview',
    statuses: ACTIVE_STATUSES,
    value: (s) => s.active,
    accent: 'text-sky-600',
  },
  {
    key: 'applied',
    label: 'Applied',
    hint: 'Waiting for an answer',
    statuses: ['applied'],
    value: (s) => s.by_status.applied,
    accent: 'text-indigo-600',
  },
  {
    key: 'interviewing',
    label: 'Interviewing',
    hint: 'Screening + interview',
    statuses: ['screening', 'interview'],
    value: (s) => s.by_status.screening + s.by_status.interview,
    accent: 'text-orange-600',
  },
  {
    key: 'rejected',
    label: 'Rejected',
    hint: 'Kept for the record',
    statuses: ['rejected'],
    value: (s) => s.by_status.rejected,
    accent: 'text-rose-600',
  },
  { key: 'total', label: 'Total', hint: 'Every opportunity', statuses: [], value: (s) => s.total, accent: 'text-slate-900' },
]

interface Props {
  stats: ApplicationStats | undefined
  selected: ApplicationStatus[]
  onSelect: (statuses: ApplicationStatus[]) => void
}

export function KpiCards({ stats, selected, onSelect }: Props) {
  return (
    <section aria-label="Summary" className="space-y-3">
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5">
        {CARDS.map((card) => {
          const active = sameSet(selected, card.statuses)
          return (
            <button
              key={card.key}
              type="button"
              onClick={() => onSelect(active && card.statuses.length ? [] : card.statuses)}
              aria-pressed={active}
              className={`rounded-xl border bg-white p-4 text-left shadow-sm transition hover:border-indigo-300 hover:shadow focus-visible:outline-2 focus-visible:outline-indigo-500 ${
                active ? 'border-indigo-400 ring-2 ring-indigo-100' : 'border-slate-200'
              }`}
            >
              <div className="text-xs font-medium tracking-wide text-slate-500 uppercase">{card.label}</div>
              <div className={`mt-1 text-3xl font-semibold tabular-nums ${card.accent}`}>
                {stats ? card.value(stats) : <span className="inline-block h-8 w-10 animate-pulse rounded bg-slate-100" />}
              </div>
              <div className="mt-1 text-xs text-slate-400">{card.hint}</div>
            </button>
          )
        })}
      </div>
      {stats && stats.total > 0 && <PipelineBar stats={stats} />}
    </section>
  )
}

function PipelineBar({ stats }: { stats: ApplicationStats }) {
  const present = STATUSES.filter((s) => stats.by_status[s] > 0)
  return (
    <div className="rounded-xl border border-slate-200 bg-white px-4 py-3 shadow-sm">
      <div className="flex h-2.5 overflow-hidden rounded-full bg-slate-100" role="img" aria-label="Applications by status">
        {present.map((s) => (
          <div
            key={s}
            className={STATUS_STYLE[s].solid}
            style={{ width: `${(stats.by_status[s] / stats.total) * 100}%` }}
            title={`${STATUS_LABEL[s]}: ${stats.by_status[s]}`}
          />
        ))}
      </div>
      <div className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-xs text-slate-600">
        {present.map((s) => (
          <span key={s} className="inline-flex items-center gap-1.5">
            <span className={`size-2 rounded-full ${STATUS_STYLE[s].solid}`} aria-hidden />
            {STATUS_LABEL[s]} <span className="font-medium tabular-nums text-slate-900">{stats.by_status[s]}</span>
          </span>
        ))}
      </div>
    </div>
  )
}
