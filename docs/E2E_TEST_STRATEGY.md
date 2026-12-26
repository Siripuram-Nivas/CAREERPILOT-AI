# E2E Test Strategy (Phase 6)

Tooling: Playwright (`frontend/playwright.config.ts`, `@playwright/test`
+ `@axe-core/playwright`), Chromium only. Config: `baseURL
http://localhost:5173`, 120 s test timeout, 15 s expect timeout, 1 worker
(backend rate limits + shared Atlas), trace/screenshot/video **on failure**,
HTML report to `playwright-report/`.

## Environment

Two `webServer` processes managed by Playwright:
- backend: `python -m uvicorn app.main:app --port 8000` (cwd `../backend`,
  loads `backend/.env` incl. Atlas; health URL gated)
- frontend: `npm run dev --port 5173` with `VITE_API_BASE_URL=http://localhost:8000`

Tests create **synthetic accounts** with unique emails per run
(`e2e/helpers.ts: uniqueEmail/registerViaUi/loginViaUi`); no production
records are touched destructively (test users accumulate in the dev Atlas
DB — harmless, deletable by email prefix `e2e.`).

## Suites (13 tests, all passing)

| File | Covers |
|------|--------|
| `e2e/auth.spec.ts` (5) | protected redirect, invalid login error, register→onboarding, duplicate 409, HttpOnly cookie + rotation on reload + absent from JS storage, logout, relogin |
| `e2e/journey.spec.ts` (2) | full student journey (register→profile→recommendations→gaps→roadmap+task toggle→assessment submit→analytics→coach→BFS) and career search/details |
| `e2e/responsive-a11y.spec.ts` (6) | mobile 390 drawer, tablet 768 no-overflow, desktop sidebar, axe (login+dashboard), keyboard focus |

## Principles

- Assert on backend-provided values (scores, percentages) via visible text,
  never recompute in tests beyond what the API returned.
- Answer secrecy: assert questions contain no `correct_index`/explanations
  before submission (also unit-tested).
- AI Lab: only supported modules asserted as executed (BFS path/goal);
  minimax/inference limitations are documented in-product, not asserted as working.
- Failures produce screenshot+trace+video artifacts in `test-results/`.

## Running

```powershell
cd frontend
npm run test:e2e            # full suite (starts backend+frontend)
npx playwright test e2e/auth.spec.ts
npx playwright show-report  # html report
```

Requires `backend/.env` with a reachable MongoDB (Atlas or local) — without
it the backend webServer health gate fails and E2E cannot start (by design;
mocked suites still cover logic).
