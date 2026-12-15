export function TechPills({ tags, max = Infinity, highlight = [] }: { tags: string[]; max?: number; highlight?: string[] }) {
  if (tags.length === 0) return <span className="text-slate-400">—</span>
  const shown = tags.slice(0, max)
  const rest = tags.length - shown.length
  return (
    <div className="flex flex-wrap gap-1">
      {shown.map((tag) => (
        <span
          key={tag}
          className={`rounded-md px-1.5 py-0.5 font-mono text-[11px] ${
            highlight.includes(tag) ? 'bg-indigo-100 text-indigo-800' : 'bg-slate-100 text-slate-700'
          }`}
        >
          {tag}
        </span>
      ))}
      {rest > 0 && (
        <span className="rounded-md px-1 py-0.5 text-[11px] text-slate-500" title={tags.slice(max).join(', ')}>
          +{rest}
        </span>
      )}
    </div>
  )
}
