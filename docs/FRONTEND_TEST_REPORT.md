# Frontend Test Report (Phase 5)

Date: 2026-12-26. Tooling: Vitest 3 + Testing Library (jsdom), mocked `fetch`
/ mocked auth API. Playwright E2E was **not** run (browser binaries not
installed in this environment); instead a live HTTP journey against the real
backend + built `preview` server was executed (below).

## Unit/component tests — 11 passed

```
src/test/apiClient.test.ts        (5)  envelope parse, ApiError mapping,
                                       401→single refresh→retry once,
                                       no infinite retry, sessionStorage-only refresh token
src/test/authPages.test.tsx       (3)  login validation blocks submit,
                                       valid login calls API, register password-mismatch
src/test/roadmapAssessment.test.tsx (3) blocked-task badge/copy, complete-task toggle,
                                       assessment renders questions with NO correct_index/
                                       explanation in DOM and submit disabled until answered
```

Command: `cd frontend && npm test` → **3 files, 11 tests passed**.

## Production build

`npm run build` (`tsc -b && vite build`) — **succeeded**
(`dist/index.html` 0.87 kB, JS 962 kB / gzip 281 kB; chunk-size warning only —
Recharts is the main weight, acceptable for this scope).
Typecheck `tsc -b` clean. `vite preview` served the build; `/` returned the
app shell with root div and assets.

## Live end-to-end smoke (real backend + Atlas, via HTTP)

Executed against the running FastAPI server (same contracts the UI calls):
health `healthy`; register `201` with refresh token + `expires_in=15`;
`/me` 200; completion 17% (fresh profile); PATCH profile 200;
recommendations 200 (top: full-stack-developer, 38.24%); compatibility 200;
skill-gaps 200 (2 met / 6 gaps); roadmap generate 200 (6 tasks after mastery
skipping, 6-week schedule); questions 200 with no `correct_index` in payload;
submit 201 (observed 3/3, estimated intermediate/low-confidence);
analytics dashboard+skills 200; refresh rotation 200; BFS 200; coach 200.

## Backend regression

`cd backend && python -m pytest tests -q` → **91 passed, 6 skipped**
(real-DB opt-in off). The two Phase-5 wiring fixes (plan endpoint, classifier
serialization, planner state handling) did not break existing tests.

## Not covered / limitations

- No Playwright browser E2E (no browser binaries available); responsive
  behaviour is implemented via CSS breakpoints and verified by code/ARIA
  tests, not by device emulation.
- Visual regression/screenshot testing not performed.
- AI Lab minimax/inference limitations are backend-side (documented in UI).
