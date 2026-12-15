import { useState } from 'react'
import type { KeyboardEvent } from 'react'

interface Props {
  label: string
  values: string[]
  onChange: (values: string[]) => void
  placeholder?: string
  normalize?: (value: string) => string
}

export function TagInput({ label, values, onChange, placeholder, normalize = (v) => v.trim() }: Props) {
  const [draft, setDraft] = useState('')

  const commit = (text: string) => {
    const added = text
      .split(',')
      .map(normalize)
      .filter((v) => v && !values.includes(v))
    if (added.length) onChange([...values, ...added])
    setDraft('')
  }

  const onKeyDown = (e: KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'Enter' || e.key === ',') {
      e.preventDefault()
      commit(draft)
    } else if (e.key === 'Backspace' && !draft && values.length) {
      onChange(values.slice(0, -1))
    }
  }

  return (
    <label className="block">
      <span className="mb-1 block text-xs font-medium text-slate-600">{label}</span>
      <div className="flex min-h-9 flex-wrap items-center gap-1 rounded-lg border border-slate-300 bg-white px-2 py-1 focus-within:border-indigo-400 focus-within:ring-2 focus-within:ring-indigo-100">
        {values.map((v) => (
          <span key={v} className="inline-flex items-center gap-1 rounded-md bg-indigo-50 px-1.5 py-0.5 text-xs text-indigo-800">
            {v}
            <button
              type="button"
              onClick={() => onChange(values.filter((x) => x !== v))}
              className="text-indigo-400 hover:text-indigo-700"
              aria-label={`Remove ${v}`}
            >
              ×
            </button>
          </span>
        ))}
        <input
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          onKeyDown={onKeyDown}
          onBlur={() => draft && commit(draft)}
          placeholder={values.length ? '' : placeholder}
          className="min-w-20 flex-1 bg-transparent py-0.5 text-sm outline-none placeholder:text-slate-400"
        />
      </div>
    </label>
  )
}
