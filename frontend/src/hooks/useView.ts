import { useCallback, useEffect, useState } from 'react'

import { parseView, serializeView } from '../lib/filters'
import type { Filters, ViewState } from '../lib/filters'

/** The dashboard view (filters, sort, page, open application) lives in the URL, so any view can be bookmarked. */
export function useView() {
  const [view, setView] = useState<ViewState>(() => parseView(window.location.search))

  useEffect(() => {
    const url = serializeView(view) || window.location.pathname
    if (url !== window.location.search) window.history.replaceState(null, '', url)
  }, [view])

  useEffect(() => {
    const onPop = () => setView(parseView(window.location.search))
    window.addEventListener('popstate', onPop)
    return () => window.removeEventListener('popstate', onPop)
  }, [])

  const update = useCallback((patch: Partial<ViewState>) => setView((prev) => ({ ...prev, ...patch })), [])
  const setFilters = useCallback(
    (filters: Filters) => setView((prev) => ({ ...prev, filters, page: 0 })),
    [],
  )
  return { view, update, setFilters }
}
