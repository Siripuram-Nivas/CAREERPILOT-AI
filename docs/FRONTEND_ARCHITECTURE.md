# Frontend Architecture (Phase 5)

Stack: Vite 7 + React 19 + TypeScript (strict) + Tailwind CSS v4 +
React Router 7 + TanStack Query 5 + React Hook Form/Zod + Lucide + Recharts.
The pre-existing `frontend/` contained only empty directories; the app was
initialized inside it (see `PHASE_5_FRONTEND_ASSESSMENT.md`).

## Structure (as built)

```
frontend/
  index.html / vite.config.ts / tsconfig.json / .env.example
  src/
    main.tsx                 Providers: QueryClient, AuthProvider, Router
    app/App.tsx              Route table (public auth + ProtectedRoute shell)
    styles/index.css         @theme design tokens (approved palette/fonts), .card
    types/api.ts             Backend contract types (envelope, auth, profile,
                             careers, recommendations, gaps, roadmaps,
                             assessments, analytics)
    context/AuthContext.tsx  Session state, token handlers, restore-on-load
    services/api/
      client.ts              fetch wrapper: envelope, ApiError, 401→refresh once
      authApi/profileApi/careerApi/recommendationApi/skillGapApi/
      roadmapApi/progressApi/assessmentApi/analyticsApi/aiCoachApi/aiLabApi
    components/
      layout.tsx             AppLayout (fixed/collapsible/mobile sidebar), Topbar,
                             SidebarContent, ProtectedRoute, NAV_ITEMS
      common.tsx             Button, Input, Textarea, Select, Field, Badge,
                             ProgressBar, Skeleton/LoadingState, EmptyState,
                             ErrorState, StatCard, PageHeader, Dialog
    pages/
      AuthPages.tsx          LoginPage, RegisterPage
      ProfilePages.tsx       ProfileForm (shared), ProfilePage, OnboardingPage
      DashboardPage.tsx
      CareerPages.tsx        CareerDiscoveryPage, RecommendationsPage
      SkillGapRoadmapPages.tsx SkillGapPage, RoadmapPage, RoadmapTaskCard
      PlacementAnalyticsPages.tsx PlacementPrepPage, AnalyticsPage
      CoachLabSettingsPages.tsx CareerCoachPage, AILabPage, SettingsPage, NotFoundPage
    test/                    Vitest suites
```

Pages are grouped into a few files by domain rather than one folder per page;
components stay small and reusable. No component library beyond Lucide icons.

## Data flow

- TanStack Query owns server state (`useQuery` reads, `useMutation` writes);
  mutations invalidate affected keys (profile, roadmap, progress, analytics,
  history). No business calculations in the client: scores, gaps, schedules,
  analytics and assessment results are rendered from backend payloads.
- Forms: React Hook Form + Zod schemas mirroring backend validation
  (e.g. password ≥8 with letter+digit); server remains authoritative.
- Routing: public `/login`, `/register`; everything else inside
  `ProtectedRoute` + `AppLayout`. Unknown authenticated paths → in-app 404.

## Design system

Tokens live once in `src/styles/index.css` (`@theme`): bg `#F8F7F0`, primary
`#166534`, accent `#A7F3D0`, ink `#202923`, muted `#718078`, card `#FFFFFF`,
border `#E5E7EB`, success/warning/error tints; Plus Jakarta Sans headings,
Inter body, tabular nums for metrics (`.tnum`). 8px spacing rhythm via
Tailwind scale, 16px card radius (`.card`), 10px control radius, visible
`:focus-visible` outlines, sidebar 260px / collapsed 80px / mobile slide-out.

## Auth/session architecture

`AuthContext` holds the access token in memory only. The refresh token
(returned in response bodies by the current backend contract) is kept in
`sessionStorage`. On load, one refresh exchange restores the session (which
also rotates the token). `client.ts` registers handlers with the provider:
on any `401` it performs a single-flight refresh and retries the original
request exactly once; failure clears the session (no retry loops).
Security implications are documented in `FRONTEND_API_INTEGRATION.md`.
