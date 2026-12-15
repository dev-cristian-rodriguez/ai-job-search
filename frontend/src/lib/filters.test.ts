import { describe, expect, it } from 'vitest'

import { DEFAULT_VIEW, filtersToParams, parseView, serializeView } from './filters'
import type { ViewState } from './filters'

describe('view <-> URL', () => {
  it('round-trips every filter', () => {
    const view: ViewState = {
      ...DEFAULT_VIEW,
      filters: {
        status: ['applied', 'rejected'],
        country: ['US', 'CO'],
        remote_type: ['remote'],
        tech_stack: ['python', 'react'],
        min_salary: 90000,
        q: 'acme',
      },
      sort: 'salary',
      order: 'asc',
      page: 2,
      app: 7,
    }
    expect(parseView(serializeView(view))).toEqual(view)
  })

  it('defaults serialize to an empty query string', () => {
    expect(serializeView(DEFAULT_VIEW)).toBe('')
  })

  it('drops invalid values instead of failing', () => {
    const view = parseView('?status=ghosted&status=offer&remote_type=moon&min_salary=abc&sort=evil&page=-1&app=x')
    expect(view.filters.status).toEqual(['offer'])
    expect(view.filters.remote_type).toEqual([])
    expect(view.filters.min_salary).toBeNull()
    expect(view.sort).toBe('updated_at')
    expect(view.page).toBe(0)
    expect(view.app).toBeNull()
  })

  it('accepts comma-separated lists and normalizes case', () => {
    const view = parseView('?country=us,co&tech_stack=Python,REACT')
    expect(view.filters.country).toEqual(['US', 'CO'])
    expect(view.filters.tech_stack).toEqual(['python', 'react'])
  })

  it('API params repeat keys and skip empties', () => {
    const params = filtersToParams({ ...DEFAULT_VIEW.filters, status: ['applied', 'interview'], q: '  ' })
    expect(params.getAll('status')).toEqual(['applied', 'interview'])
    expect(params.has('q')).toBe(false)
  })
})
