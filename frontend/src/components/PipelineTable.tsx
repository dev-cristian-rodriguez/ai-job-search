import { createColumnHelper, tableFeatures, useTable } from '@tanstack/react-table'

import { countryName, formatSalary, relativeTime, dateTime } from '../lib/format'
import { REMOTE_LABEL } from '../lib/status'
import type { Application, SortKey, SortOrder } from '../types/api'
import { StatusBadge } from './StatusBadge'
import { TechPills } from './TechPills'

interface ColumnMeta {
  /** Server-side sort key for this column; absent = not sortable. */
  sortKey?: SortKey
  className?: string
}

// Sorting and pagination happen on the server (the API has the whole dataset), so the table only needs its core
// features: columns, headers and rows. Stable module-level definitions, as TanStack Table v9 expects.
const features = tableFeatures({ columnMeta: {} as ColumnMeta })
const helper = createColumnHelper<typeof features, Application>()

const REMOTE_TONE = {
  remote: 'text-emerald-700',
  hybrid: 'text-amber-700',
  onsite: 'text-slate-700',
  unknown: 'text-slate-400',
} as const

const columns = helper.columns([
  helper.accessor((a) => a.opportunity.title, {
    id: 'role',
    header: 'Role',
    meta: { sortKey: 'company', className: 'min-w-64' },
    cell: ({ row }) => (
      <div>
        <div className="font-medium text-slate-900">{row.original.opportunity.title}</div>
        <div className="text-slate-600">
          {row.original.opportunity.company}
          <span className="ml-1.5 text-xs text-slate-400">· {row.original.opportunity.source}</span>
        </div>
      </div>
    ),
  }),
  helper.accessor((a) => a.opportunity.country, {
    id: 'country',
    header: 'Country',
    cell: (info) => <span title={info.getValue() ?? undefined}>{countryName(info.getValue())}</span>,
  }),
  helper.accessor((a) => a.opportunity.remote_type, {
    id: 'remote',
    header: 'Work model',
    cell: (info) => <span className={`font-medium ${REMOTE_TONE[info.getValue()]}`}>{REMOTE_LABEL[info.getValue()]}</span>,
  }),
  helper.accessor((a) => a.opportunity.salary_max ?? a.opportunity.salary_min, {
    id: 'salary',
    header: 'Salary',
    meta: { sortKey: 'salary', className: 'whitespace-nowrap tabular-nums' },
    cell: ({ row }) => {
      const o = row.original.opportunity
      return formatSalary(o.salary_min, o.salary_max, o.currency)
    },
  }),
  helper.accessor((a) => a.opportunity.tech_stack, {
    id: 'stack',
    header: 'Tech stack',
    meta: { className: 'max-w-64' },
    cell: (info) => <TechPills tags={info.getValue()} max={4} />,
  }),
  helper.accessor('status', {
    header: 'Status',
    cell: (info) => <StatusBadge status={info.getValue()} />,
  }),
  helper.accessor('updated_at', {
    header: 'Last update',
    meta: { sortKey: 'updated_at', className: 'whitespace-nowrap' },
    cell: (info) => (
      <time dateTime={info.getValue()} title={dateTime(info.getValue())} className="text-slate-600">
        {relativeTime(info.getValue())}
      </time>
    ),
  }),
  helper.display({
    id: 'open',
    header: () => <span className="sr-only">Details</span>,
    cell: () => <span className="text-sm font-medium whitespace-nowrap text-indigo-600 group-hover:text-indigo-800">Details →</span>,
  }),
])

interface Props {
  rows: Application[]
  total: number
  loading: boolean
  sort: SortKey
  order: SortOrder
  onSort: (sort: SortKey, order: SortOrder) => void
  page: number
  pageSize: number
  onPage: (page: number) => void
  selectedId: number | null
  onOpen: (id: number) => void
}

export function PipelineTable({ rows, total, loading, sort, order, onSort, page, pageSize, onPage, selectedId, onOpen }: Props) {
  const table = useTable({ features, columns, data: rows })
  const pages = Math.max(1, Math.ceil(total / pageSize))
  const from = total === 0 ? 0 : page * pageSize + 1
  const to = Math.min(total, (page + 1) * pageSize)

  return (
    <section aria-label="Applications" className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
      <div className="overflow-x-auto">
        <table className="w-full text-left text-sm">
          <thead className="border-b border-slate-200 bg-slate-50/80 text-xs font-medium tracking-wide text-slate-500 uppercase">
            {table.getHeaderGroups().map((group) => (
              <tr key={group.id}>
                {group.headers.map((header) => {
                  const meta = header.column.columnDef.meta
                  const sortKey = meta?.sortKey
                  const current = sortKey === sort
                  return (
                    <th
                      key={header.id}
                      scope="col"
                      className={`px-4 py-2.5 whitespace-nowrap ${meta?.className ?? ''}`}
                      aria-sort={current ? (order === 'asc' ? 'ascending' : 'descending') : undefined}
                    >
                      {header.isPlaceholder ? null : sortKey ? (
                        <button
                          type="button"
                          onClick={() => onSort(sortKey, current && order === 'desc' ? 'asc' : 'desc')}
                          className={`inline-flex items-center gap-1 uppercase hover:text-slate-900 ${current ? 'text-slate-900' : ''}`}
                        >
                          <table.FlexRender header={header} />
                          <span aria-hidden className={current ? '' : 'opacity-30'}>
                            {current && order === 'asc' ? '↑' : '↓'}
                          </span>
                        </button>
                      ) : (
                        <table.FlexRender header={header} />
                      )}
                    </th>
                  )
                })}
              </tr>
            ))}
          </thead>
          <tbody className={`divide-y divide-slate-100 transition-opacity ${loading ? 'opacity-60' : ''}`}>
            {table.getRowModel().rows.map((row) => (
              <tr
                key={row.id}
                onClick={() => onOpen(row.original.id)}
                onKeyDown={(e) => e.key === 'Enter' && onOpen(row.original.id)}
                tabIndex={0}
                aria-selected={row.original.id === selectedId}
                className={`group cursor-pointer align-top outline-none hover:bg-indigo-50/40 focus-visible:bg-indigo-50 ${
                  row.original.id === selectedId ? 'bg-indigo-50/70' : ''
                } ${row.original.status === 'rejected' || row.original.status === 'archived' ? 'text-slate-500' : ''}`}
              >
                {row.getAllCells().map((cell) => (
                  <td key={cell.id} className={`px-4 py-3 ${cell.column.columnDef.meta?.className ?? ''}`}>
                    <table.FlexRender cell={cell} />
                  </td>
                ))}
              </tr>
            ))}
            {rows.length === 0 && !loading && (
              <tr>
                <td colSpan={columns.length} className="px-4 py-12 text-center text-slate-500">
                  No applications match these filters.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
      <footer className="flex items-center justify-between border-t border-slate-200 px-4 py-2.5 text-sm text-slate-600">
        <span className="tabular-nums">
          {from}–{to} of {total}
        </span>
        <div className="flex items-center gap-2">
          <button
            type="button"
            disabled={page === 0}
            onClick={() => onPage(page - 1)}
            className="rounded-md border border-slate-200 px-2.5 py-1 hover:bg-slate-50 disabled:opacity-40"
          >
            Previous
          </button>
          <span className="tabular-nums">
            {page + 1} / {pages}
          </span>
          <button
            type="button"
            disabled={page + 1 >= pages}
            onClick={() => onPage(page + 1)}
            className="rounded-md border border-slate-200 px-2.5 py-1 hover:bg-slate-50 disabled:opacity-40"
          >
            Next
          </button>
        </div>
      </footer>
    </section>
  )
}
