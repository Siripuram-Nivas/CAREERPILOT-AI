# Playwright Test Report (Phase 6)

Date: 2026-12-26. Chromium (Playwright bundled), frontend dev server +
uvicorn backend against MongoDB Atlas (synthetic `@example.com` accounts).

## Result: 13 passed, 0 failed (47.5 s)

```
auth.spec.ts        5 passed
  ✓ protected route redirects to login when unauthenticated
  ✓ invalid login shows backend error
  ✓ registration reaches onboarding; duplicate email is rejected
  ✓ refresh token is HttpOnly, rotates on reload, absent from JS storage
  ✓ valid login works after logout
journey.spec.ts     2 passed
  ✓ register → profile → recommendations → gaps → roadmap (task toggle verified
    checked in UI) → assessment (submit disabled until answered; observed score
    + estimated mastery shown) → analytics → coach → BFS (A → B → D)
  ✓ career discovery search + details
responsive-a11y     6 passed
  ✓ mobile 390 drawer, tablet 768 no-overflow, desktop 1440 sidebar
  ✓ axe login (0 critical/serious), axe dashboard (0 critical/serious)
  ✓ keyboard focus reaches form controls
```

## Bugs found by E2E and fixed

1. **CORS preflight**: `X-CareerPilot-Request` missing from backend
   `allow_headers` broke cookie refresh in browsers (invisible to curl/unit
   tests). Added to the allowlist.
2. **Registration redirect race**: premature onboarding navigation before the
   register response caused login/dashboard bounces. Fixed with a synchronous
   submitted-ref guard.
3. **StrictMode refresh race**: concurrent mount refreshes mimicked token
   reuse. Fixed with a single-flight refresh promise + session-generation guard.
4. **Stale roadmap snapshot**: page rendered the generate-mutation data over
   the refetched roadmap, so completed tasks never appeared checked. Fixed
   query precedence.
5. Duplicate "Generate recommendations" buttons (header + empty state) removed.

## Artifacts

Screenshots/traces/videos captured on failure in `frontend/test-results/`
(failing runs during development produced these; final run is green).
HTML report: `frontend/playwright-report/` (regenerated per run).
