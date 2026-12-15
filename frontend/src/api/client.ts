import { filtersToParams } from '../lib/filters'
import type { Filters } from '../lib/filters'
import type { ApplicationDetail, ApplicationList, ApplicationStats, SortKey, SortOrder } from '../types/api'

const BASE_URL = (import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000').replace(/\/$/, '')
const VIEW_KEY = import.meta.env.VITE_VIEW_API_KEY ?? ''

export class ApiError extends Error {
  readonly status: number

  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

async function get<T>(path: string, params?: URLSearchParams): Promise<T> {
  const query = params && params.toString() ? `?${params}` : ''
  let response: Response
  try {
    response = await fetch(`${BASE_URL}${path}${query}`, {
      headers: VIEW_KEY ? { 'X-View-Key': VIEW_KEY } : undefined,
    })
  } catch {
    throw new ApiError(0, `Cannot reach the API at ${BASE_URL}. Is the backend running?`)
  }
  if (!response.ok) {
    let detail = response.statusText
    try {
      const body = await response.json()
      detail = typeof body.detail === 'string' ? body.detail : JSON.stringify(body.detail)
    } catch {
      /* not JSON */
    }
    throw new ApiError(response.status, detail)
  }
  return response.json() as Promise<T>
}

export interface ListQuery {
  filters: Filters
  sort: SortKey
  order: SortOrder
  limit: number
  offset: number
}

export const api = {
  baseUrl: BASE_URL,

  listApplications({ filters, sort, order, limit, offset }: ListQuery) {
    const params = filtersToParams(filters)
    params.set('sort', sort)
    params.set('order', order)
    params.set('limit', String(limit))
    params.set('offset', String(offset))
    return get<ApplicationList>('/api/applications', params)
  },

  stats(filters: Filters) {
    return get<ApplicationStats>('/api/applications/stats', filtersToParams({ ...filters, status: [] }))
  },

  application(id: number) {
    return get<ApplicationDetail>(`/api/applications/${id}`)
  },
}
