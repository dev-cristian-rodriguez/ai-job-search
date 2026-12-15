import { useQuery } from '@tanstack/react-query'
import { useEffect, useRef } from 'react'
import type { ReactNode } from 'react'

import { api } from '../api/client'
import { countryName, dateTime, formatSalary, shortDate } from '../lib/format'
import { REMOTE_LABEL } from '../lib/status'
import { ResumePanel } from './ResumePanel'
import { StatusBadge } from './StatusBadge'
import { TechPills } from './TechPills'
import { Timeline } from './Timeline'

function Section({ title, children, aside }: { title: string; children: ReactNode; aside?: ReactNode }) {
  return (
    <section className="space-y-3 border-t border-slate-200 px-6 py-5">
      <div className="flex items-center justify-between">
        <h3 className="text-xs font-semibold tracking-wide text-slate-500 uppercase">{title}</h3>
        {aside}
      </div>
      {children}
    </section>
  )
}

function Fact({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div>
      <dt className="text-xs text-slate-500">{label}</dt>
      <dd className="mt-0.5 text-sm font-medium text-slate-900">{children}</dd>
    </div>
  )
}

export function DetailDrawer({ id, onClose }: { id: number | null; onClose: () => void }) {
  const closeRef = useRef<HTMLButtonElement>(null)
  const query = useQuery({ queryKey: ['application', id], queryFn: () => api.application(id as number), enabled: id !== null })

  useEffect(() => {
    if (id === null) return
    closeRef.current?.focus()
    const onKey = (e: KeyboardEvent) => e.key === 'Escape' && onClose()
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [id, onClose])

  if (id === null) return null
  const app = query.data
  const opp = app?.opportunity

  return (
    <div className="fixed inset-0 z-40" role="dialog" aria-modal="true" aria-labelledby="drawer-title">
      <div className="absolute inset-0 bg-slate-900/30 backdrop-blur-[1px]" onClick={onClose} aria-hidden />
      <aside className="absolute inset-y-0 right-0 flex w-full max-w-2xl flex-col bg-white shadow-2xl">
        <header className="flex items-start gap-3 px-6 py-5">
          <div className="min-w-0 flex-1">
            {opp ? (
              <>
                <p className="text-sm text-slate-500">{opp.company}</p>
                <h2 id="drawer-title" className="text-xl font-semibold text-slate-900">
                  {opp.title}
                </h2>
                <div className="mt-2 flex flex-wrap items-center gap-2 text-sm">
                  <StatusBadge status={app.status} />
                  {app.applied_at && <span className="text-slate-500">Applied {shortDate(app.applied_at)}</span>}
                  {opp.job_url && (
                    <a
                      href={opp.job_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="font-medium text-indigo-600 hover:text-indigo-800"
                    >
                      Job posting ↗
                    </a>
                  )}
                </div>
              </>
            ) : (
              <h2 id="drawer-title" className="text-xl font-semibold text-slate-400">
                {query.isError ? 'Could not load application' : 'Loading…'}
              </h2>
            )}
          </div>
          <button
            ref={closeRef}
            type="button"
            onClick={onClose}
            className="rounded-md p-1.5 text-slate-500 hover:bg-slate-100 hover:text-slate-900"
            aria-label="Close details"
          >
            ✕
          </button>
        </header>

        <div className="flex-1 overflow-y-auto pb-8">
          {query.isError && <p className="px-6 text-sm text-rose-700">{(query.error as Error).message}</p>}
          {app && opp && (
            <>
              <Section title="Opportunity">
                <dl className="grid grid-cols-2 gap-4 sm:grid-cols-3">
                  <Fact label="Country">{countryName(opp.country)}</Fact>
                  <Fact label="Work model">{REMOTE_LABEL[opp.remote_type]}</Fact>
                  <Fact label="Salary / year">{formatSalary(opp.salary_min, opp.salary_max, opp.currency)}</Fact>
                  <Fact label="Source">{opp.source}</Fact>
                  <Fact label="Found">{dateTime(opp.created_at)}</Fact>
                  <Fact label="Last update">{dateTime(app.updated_at)}</Fact>
                </dl>
                <TechPills tags={opp.tech_stack} />
                {opp.summary && <p className="text-sm whitespace-pre-line text-slate-700">{opp.summary}</p>}
                {app.notes && (
                  <p className="rounded-lg bg-amber-50 px-3 py-2 text-sm whitespace-pre-line text-amber-900">{app.notes}</p>
                )}
              </Section>

              <Section title="Tailored resume" aside={<span className="text-xs text-slate-400">{app.resumes.length} version(s)</span>}>
                <ResumePanel key={app.id} resumes={app.resumes} linkedId={app.resume?.id ?? null} />
              </Section>

              <Section title="Activity" aside={<span className="text-xs text-slate-400">{app.events.length} events</span>}>
                <Timeline events={app.events} />
              </Section>
            </>
          )}
        </div>
      </aside>
    </div>
  )
}
