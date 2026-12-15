import { useEffect, useState } from 'react'

import { useDebounced } from '../hooks/useDebounced'
import { activeFilterCount, EMPTY_FILTERS } from '../lib/filters'
import type { Filters } from '../lib/filters'
import { REMOTE_LABEL, STATUS_LABEL, STATUS_STYLE } from '../lib/status'
import { REMOTE_TYPES, STATUSES } from '../types/api'
import { TagInput } from './TagInput'

function toggle<T>(list: T[], value: T): T[] {
  return list.includes(value) ? list.filter((v) => v !== value) : [...list, value]
}

/** Text inputs are debounced locally so typing doesn't fire a request per keystroke. */
function useDebouncedField<T>(value: T, onCommit: (v: T) => void) {
  const [local, setLocal] = useState(value)
  const debounced = useDebounced(local, 300)
  useEffect(() => setLocal(value), [value])
  useEffect(() => {
    if (debounced !== value) onCommit(debounced)
  }, [debounced])
  return [local, setLocal] as const
}

export function FilterBar({ filters, onChange }: { filters: Filters; onChange: (f: Filters) => void }) {
  const set = (patch: Partial<Filters>) => onChange({ ...filters, ...patch })
  const [q, setQ] = useDebouncedField(filters.q, (v) => set({ q: v }))
  const [salary, setSalary] = useDebouncedField(filters.min_salary === null ? '' : String(filters.min_salary), (v) =>
    set({ min_salary: /^\d+$/.test(v) ? Number(v) : null }),
  )
  const count = activeFilterCount(filters)

  return (
    <section aria-label="Filters" className="space-y-4 rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      <div className="flex flex-wrap items-end gap-3">
        <label className="block min-w-56 flex-1">
          <span className="mb-1 block text-xs font-medium text-slate-600">Search</span>
          <input
            type="search"
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Role, company or summary…"
            className="h-9 w-full rounded-lg border border-slate-300 px-3 text-sm outline-none placeholder:text-slate-400 focus:border-indigo-400 focus:ring-2 focus:ring-indigo-100"
          />
        </label>
        <div className="w-44">
          <TagInput
            label="Country"
            values={filters.country}
            onChange={(country) => set({ country })}
            placeholder="US, CO…"
            normalize={(v) => v.trim().toUpperCase()}
          />
        </div>
        <div className="min-w-52 flex-1">
          <TagInput
            label="Tech stack (all of)"
            values={filters.tech_stack}
            onChange={(tech_stack) => set({ tech_stack })}
            placeholder="python, react…"
            normalize={(v) => v.trim().toLowerCase()}
          />
        </div>
        <label className="block w-36">
          <span className="mb-1 block text-xs font-medium text-slate-600">Min salary / year</span>
          <input
            inputMode="numeric"
            value={salary}
            onChange={(e) => setSalary(e.target.value.replace(/[^\d]/g, ''))}
            placeholder="90000"
            className="h-9 w-full rounded-lg border border-slate-300 px-3 text-sm tabular-nums outline-none placeholder:text-slate-400 focus:border-indigo-400 focus:ring-2 focus:ring-indigo-100"
          />
        </label>
      </div>

      <div className="flex flex-wrap items-center gap-x-6 gap-y-3">
        <fieldset className="flex flex-wrap items-center gap-1.5">
          <legend className="sr-only">Status</legend>
          <span className="mr-1 text-xs font-medium text-slate-600">Status</span>
          {STATUSES.map((s) => {
            const on = filters.status.includes(s)
            return (
              <button
                key={s}
                type="button"
                aria-pressed={on}
                onClick={() => set({ status: toggle(filters.status, s) })}
                className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-medium ring-1 ring-inset transition ${
                  on ? STATUS_STYLE[s].badge : 'bg-white text-slate-600 ring-slate-200 hover:bg-slate-50'
                }`}
              >
                <span className={`size-1.5 rounded-full ${STATUS_STYLE[s].solid}`} aria-hidden />
                {STATUS_LABEL[s]}
              </button>
            )
          })}
        </fieldset>

        <fieldset className="flex items-center gap-1.5">
          <legend className="sr-only">Work model</legend>
          <span className="mr-1 text-xs font-medium text-slate-600">Work model</span>
          <div className="inline-flex overflow-hidden rounded-lg border border-slate-200">
            {REMOTE_TYPES.map((r) => {
              const on = filters.remote_type.includes(r)
              return (
                <button
                  key={r}
                  type="button"
                  aria-pressed={on}
                  onClick={() => set({ remote_type: toggle(filters.remote_type, r) })}
                  className={`border-l border-slate-200 px-2.5 py-1 text-xs font-medium first:border-l-0 ${
                    on ? 'bg-indigo-600 text-white' : 'bg-white text-slate-600 hover:bg-slate-50'
                  }`}
                >
                  {REMOTE_LABEL[r]}
                </button>
              )
            })}
          </div>
        </fieldset>

        {count > 0 && (
          <button
            type="button"
            onClick={() => onChange(EMPTY_FILTERS)}
            className="ml-auto text-xs font-medium text-indigo-600 hover:text-indigo-800"
          >
            Clear filters ({count})
          </button>
        )}
      </div>
    </section>
  )
}
