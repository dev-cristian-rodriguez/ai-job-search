import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { useCallback } from 'react'

import { api, ApiError } from '../api/client'
import { DetailDrawer } from '../components/DetailDrawer'
import { FilterBar } from '../components/FilterBar'
import { KpiCards } from '../components/KpiCards'
import { PipelineTable } from '../components/PipelineTable'
import { useView } from '../hooks/useView'

const PAGE_SIZE = 25
const EMPTY: never[] = []

export function Dashboard() {
  const { view, update, setFilters } = useView()
  const { filters, sort, order, page } = view

  const list = useQuery({
    queryKey: ['applications', filters, sort, order, page],
    queryFn: () => api.listApplications({ filters, sort, order, limit: PAGE_SIZE, offset: page * PAGE_SIZE }),
    placeholderData: keepPreviousData,
  })
  const stats = useQuery({
    queryKey: ['stats', { ...filters, status: [] }],
    queryFn: () => api.stats(filters),
    placeholderData: keepPreviousData,
  })

  const close = useCallback(() => update({ app: null }), [update])
  const error = (list.error ?? stats.error) as ApiError | Error | null

  return (
    <div className="min-h-screen">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-7xl items-center gap-3 px-6 py-4">
          <img src="/favicon.svg" alt="" className="size-8" />
          <div>
            <h1 className="text-lg font-semibold text-slate-900">Job Hunter</h1>
            <p className="text-xs text-slate-500">Every lead, status change and agent action, in one place</p>
          </div>
          <button
            type="button"
            onClick={() => {
              void list.refetch()
              void stats.refetch()
            }}
            className="ml-auto rounded-lg border border-slate-200 px-3 py-1.5 text-sm text-slate-700 hover:bg-slate-50"
          >
            {list.isFetching ? 'Refreshing…' : 'Refresh'}
          </button>
        </div>
      </header>

      <main className="mx-auto max-w-7xl space-y-5 px-6 py-6">
        {error && (
          <div role="alert" className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">
            <strong className="font-semibold">Can’t load data.</strong> {error.message}
            {error instanceof ApiError && error.status === 401 && ' Set VITE_VIEW_API_KEY to the backend VIEW_API_KEY.'}
          </div>
        )}

        <KpiCards
          stats={stats.data}
          selected={filters.status}
          onSelect={(status) => setFilters({ ...filters, status })}
        />
        <FilterBar filters={filters} onChange={setFilters} />
        <PipelineTable
          rows={list.data?.items ?? EMPTY}
          total={list.data?.total ?? 0}
          loading={list.isFetching}
          sort={sort}
          order={order}
          onSort={(s, o) => update({ sort: s, order: o, page: 0 })}
          page={page}
          pageSize={PAGE_SIZE}
          onPage={(p) => update({ page: p })}
          selectedId={view.app}
          onOpen={(id) => update({ app: id })}
        />
      </main>

      <DetailDrawer id={view.app} onClose={close} />
    </div>
  )
}
