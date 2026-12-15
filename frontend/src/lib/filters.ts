import { REMOTE_TYPES, STATUSES } from '../types/api'
import type { ApplicationStatus, RemoteType, SortKey, SortOrder } from '../types/api'

export interface Filters {
  status: ApplicationStatus[]
  country: string[]
  remote_type: RemoteType[]
  tech_stack: string[]
  min_salary: number | null
  q: string
}

export interface ViewState {
  filters: Filters
  sort: SortKey
  order: SortOrder
  page: number
  /** Application open in the detail drawer. */
  app: number | null
}

export const EMPTY_FILTERS: Filters = {
  status: [],
  country: [],
  remote_type: [],
  tech_stack: [],
  min_salary: null,
  q: '',
}

const SORT_KEYS: SortKey[] = ['updated_at', 'created_at', 'applied_at', 'company', 'salary']

export const DEFAULT_VIEW: ViewState = { filters: EMPTY_FILTERS, sort: 'updated_at', order: 'desc', page: 0, app: null }

function list(params: URLSearchParams, key: string): string[] {
  return params
    .getAll(key)
    .flatMap((v) => v.split(','))
    .map((v) => v.trim())
    .filter(Boolean)
}

function positiveInt(value: string | null): number | null {
  if (value === null || !/^\d+$/.test(value)) return null
  return Number(value)
}

/** Reads the view from the address bar, ignoring anything invalid (links stay shareable). */
export function parseView(search: string): ViewState {
  const params = new URLSearchParams(search)
  const sort = params.get('sort') as SortKey | null
  return {
    filters: {
      status: list(params, 'status').filter((s): s is ApplicationStatus => (STATUSES as readonly string[]).includes(s)),
      country: list(params, 'country').map((c) => c.toUpperCase()),
      remote_type: list(params, 'remote_type').filter((r): r is RemoteType =>
        (REMOTE_TYPES as readonly string[]).includes(r),
      ),
      tech_stack: list(params, 'tech_stack').map((t) => t.toLowerCase()),
      min_salary: positiveInt(params.get('min_salary')),
      q: params.get('q') ?? '',
    },
    sort: sort && SORT_KEYS.includes(sort) ? sort : DEFAULT_VIEW.sort,
    order: params.get('order') === 'asc' ? 'asc' : 'desc',
    page: positiveInt(params.get('page')) ?? 0,
    app: positiveInt(params.get('app')),
  }
}

/** Query string for the API (repeated keys, no empty values). */
export function filtersToParams(filters: Filters): URLSearchParams {
  const params = new URLSearchParams()
  filters.status.forEach((s) => params.append('status', s))
  filters.country.forEach((c) => params.append('country', c))
  filters.remote_type.forEach((r) => params.append('remote_type', r))
  filters.tech_stack.forEach((t) => params.append('tech_stack', t))
  if (filters.min_salary !== null) params.set('min_salary', String(filters.min_salary))
  if (filters.q.trim()) params.set('q', filters.q.trim())
  return params
}

/** Address-bar form of the view: only what differs from the defaults. */
export function serializeView(view: ViewState): string {
  const params = filtersToParams(view.filters)
  if (view.sort !== DEFAULT_VIEW.sort) params.set('sort', view.sort)
  if (view.order !== DEFAULT_VIEW.order) params.set('order', view.order)
  if (view.page > 0) params.set('page', String(view.page))
  if (view.app !== null) params.set('app', String(view.app))
  const text = params.toString()
  return text ? `?${text}` : ''
}

export function activeFilterCount(filters: Filters): number {
  return (
    filters.status.length +
    filters.country.length +
    filters.remote_type.length +
    filters.tech_stack.length +
    (filters.min_salary !== null ? 1 : 0) +
    (filters.q.trim() ? 1 : 0)
  )
}

export function sameSet<T>(a: T[], b: T[]): boolean {
  return a.length === b.length && a.every((x) => b.includes(x))
}
