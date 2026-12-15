import { useState } from 'react'
import Markdown from 'react-markdown'

import { shortDate } from '../lib/format'
import type { Resume } from '../types/api'

export function ResumePanel({ resumes, linkedId }: { resumes: Resume[]; linkedId: number | null }) {
  const [selectedId, setSelectedId] = useState<number | null>(linkedId ?? resumes[0]?.id ?? null)
  const [raw, setRaw] = useState(false)
  const resume = resumes.find((r) => r.id === selectedId) ?? resumes[0]

  if (!resume) return <p className="text-sm text-slate-500">No tailored resume yet.</p>

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center gap-2">
        {resumes.length > 1 ? (
          <select
            value={resume.id}
            onChange={(e) => setSelectedId(Number(e.target.value))}
            className="rounded-md border border-slate-300 bg-white px-2 py-1 text-sm"
            aria-label="Resume version"
          >
            {resumes.map((r) => (
              <option key={r.id} value={r.id}>
                v{r.id} · {r.title} · {shortDate(r.created_at)}
                {r.id === linkedId ? ' (linked)' : ''}
              </option>
            ))}
          </select>
        ) : (
          <span className="text-sm font-medium text-slate-700">
            v{resume.id} · {resume.title} <span className="font-normal text-slate-400">· {shortDate(resume.created_at)}</span>
          </span>
        )}
        <div className="ml-auto inline-flex overflow-hidden rounded-md border border-slate-200 text-xs">
          {(['Preview', 'Markdown'] as const).map((mode) => (
            <button
              key={mode}
              type="button"
              aria-pressed={raw === (mode === 'Markdown')}
              onClick={() => setRaw(mode === 'Markdown')}
              className={`px-2.5 py-1 ${raw === (mode === 'Markdown') ? 'bg-slate-800 text-white' : 'bg-white text-slate-600'}`}
            >
              {mode}
            </button>
          ))}
        </div>
      </div>

      {resume.tailoring_notes && (
        <div className="rounded-lg border border-violet-200 bg-violet-50 px-3 py-2 text-sm text-violet-900">
          <div className="text-xs font-semibold tracking-wide text-violet-700 uppercase">Tailoring notes</div>
          <p className="mt-0.5 whitespace-pre-line">{resume.tailoring_notes}</p>
        </div>
      )}

      <div className="max-h-[28rem] overflow-auto rounded-lg border border-slate-200 bg-white p-4">
        {raw ? (
          <pre className="font-mono text-xs whitespace-pre-wrap text-slate-800">{resume.content_markdown}</pre>
        ) : (
          <article className="prose prose-sm prose-slate max-w-none">
            {/* react-markdown does not render raw HTML by default: agent-written content stays inert. */}
            <Markdown>{resume.content_markdown}</Markdown>
          </article>
        )}
      </div>
    </div>
  )
}
