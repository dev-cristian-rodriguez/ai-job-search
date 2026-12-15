# frontend — traceability dashboard

React 19 + Vite + TypeScript + Tailwind CSS v4 + TanStack Table v9 + TanStack Query. Read-only: the dashboard
never writes. Every change comes from Hermes through the API.

```bash
cd frontend
npm install
cp .env.example .env.local      # VITE_API_BASE_URL (default http://localhost:8000)
npm run dev                     # http://localhost:5173
npm test                        # vitest: URL/filter serialization, formatting
npm run build                   # typecheck + production build in dist/
```

- **KPI cards** (Active, Applied, Interviewing, Rejected, Total) with a status bar. Clicking a card filters the table.
  They follow every filter except status, so the whole funnel stays visible.
- **Filters**: search, country, tech stack (all tags must match), minimum yearly salary, status (including
  rejected), work model. The whole view (filters, sort, page, open application) lives in the URL, so any view can be
  bookmarked: `/?status=rejected&tech_stack=python`.
- **Table**: sorting and pagination run on the server.
- **Detail drawer** (`?app=<id>`): opportunity facts, every tailored resume version (Markdown preview or source, with
  the tailoring notes and gaps), and the append-only activity timeline with each email's Message-ID.

`VITE_VIEW_API_KEY` is only for a backend that sets `VIEW_API_KEY`. Never put the agent key in a `VITE_*` variable:
those end up in the browser bundle.
