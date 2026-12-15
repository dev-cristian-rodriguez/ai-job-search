import { STATUS_LABEL, STATUS_STYLE } from '../lib/status'
import type { ApplicationStatus } from '../types/api'

export function StatusBadge({ status, size = 'md' }: { status: ApplicationStatus; size?: 'sm' | 'md' }) {
  const pad = size === 'sm' ? 'px-1.5 py-0 text-[11px]' : 'px-2 py-0.5 text-xs'
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full font-medium ring-1 ring-inset ${pad} ${STATUS_STYLE[status].badge}`}
    >
      <span className={`size-1.5 rounded-full ${STATUS_STYLE[status].solid}`} aria-hidden />
      {STATUS_LABEL[status]}
    </span>
  )
}
