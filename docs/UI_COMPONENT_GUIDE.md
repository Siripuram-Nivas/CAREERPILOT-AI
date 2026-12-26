# UI Component Guide (Phase 5)

Design tokens: `frontend/src/styles/index.css` (`@theme`). Approved palette
and typography are implemented exactly as specified; do not scatter hex values
in components — use token utilities (`bg-bg`, `text-ink`, `text-muted`,
`bg-primary`, `border-border`, `bg-success/warning/error`, `bg-accent/40`).

## Common (`src/components/common.tsx`)

| Component | Use |
|-----------|-----|
| `Button` | variants primary/secondary/ghost/danger; `loading` spinner + disabled |
| `Field` + `Input`/`Textarea`/`Select` | Labelled controls with error (`role=alert`) or hint text |
| `Badge` | tones neutral/success/warning/error/accent |
| `ProgressBar` | `role=progressbar` with aria values |
| `Skeleton` / `LoadingState` | loading placeholders (sr-only label) |
| `EmptyState` | honest empty data (icon + title + message + action) |
| `ErrorState` | API failure with retry |
| `StatCard` | metric cards (tabular numerals via `.tnum`) |
| `PageHeader` | title/subtitle/actions per page |
| `Dialog` | accessible modal (`role=dialog`, aria-label, close button) |

## Layout (`src/components/layout.tsx`)

- `AppLayout`: fixed 260px sidebar (collapses to 80px icon rail on desktop
  via the topbar toggle), mobile slide-out below `md`, sticky topbar with
  page title derived from the route. Sidebar: brand, 11 nav items with
  active state, user block, logout. No decorative/nonfunctional controls.
- `ProtectedRoute`: shows a restoring-session message while the refresh
  exchange runs; redirects unauthenticated users to `/login`.

## Domain components (in page files)

- `RoadmapTaskCard` — checkbox toggle, blocked badge + prerequisite note,
  kind/level/hours badges, objectives list.
- `BreakdownBars` (Recommendations) — backend score components + evidence traces.
- `QuestionCard`/navigation is inline in PlacementPrep (option radios,
  numbered nav with answered states, confirm dialog before submit).
- `LabPanel`/`JsonResult` (AI Lab) — titled panel + raw backend JSON viewer.

## Accessibility checklist (implemented)

Semantic landmarks (`nav`, `main`, `header`, labelled sections), labelled
form controls, `aria-expanded` on breakdown toggle, `role=progressbar/alert/
status/log/dialog`, visible focus outlines, keyboard-operable native inputs,
colour contrast from the approved palette, responsive grid breakpoints
(`sm/md/lg/xl`) for sidebar, cards, tables and charts.

## Usage rules

Never hardcode scores/analytics/lab outputs in components — render backend
fields. Every page handles loading / error / empty / success explicitly.
New controls must call a real API or be removed.
