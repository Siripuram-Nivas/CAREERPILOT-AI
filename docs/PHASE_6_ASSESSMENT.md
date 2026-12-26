# Phase 6 Assessment (pre-implementation audit)

Date: 2026-12-26. Inspected: full backend (`app/**`, `tests/**`), full frontend
(`frontend/src/**`, configs), CORS/env, docs. No Docker or CI configuration existed.

## 1. Existing authentication flow (verified in code)

- Access JWT (15 min default, `ver` claim vs `users.jwt_token_version`),
  bcrypt-12 passwords, generic login errors, timing-equalized auth.
- Refresh: opaque token, SHA-256 hash at rest in `refresh_tokens`, rotation +
  reuse detection (revoke-all) in `services/refresh_token_service.py`.
- **Gap:** login/register/refresh return the raw refresh token in JSON;
  frontend stores it in `sessionStorage` (XSS-readable). Refresh/logout are
  callable cross-origin without CSRF-specific defenses beyond CORS+SameSite-n/a
  (no cookies today). Logout requires a valid access token and revokes all.
- CORS: explicit origins (`localhost:5173/3000`), `allow_credentials=True`,
  explicit methods/headers — already credential-safe shape, needs cookie settings.

## 2. Frontend API architecture

Central `services/api/client.ts` (envelope parsing, `ApiError`, single-flight
401→refresh→retry-once), per-domain `*Api.ts`, TanStack Query ownership of
server state, `AuthContext` session state. No Playwright config or tests existed;
Vitest suite: 11 tests. Bundle (Phase 5 build): single JS chunk ≈962 kB
(281 kB gzip) — Recharts + all pages eager — route-level splitting warranted.

## 3. Security concerns → Phase 6 plan

| # | Concern | Fix |
|---|---------|-----|
| 1 | Refresh token in JSON + JS-readable storage | HttpOnly cookie (`cp_refresh_token`, path `/api/v1/auth`, Secure/SameSite env-configured), never in JSON; frontend drops sessionStorage, sends `credentials:'include'` |
| 2 | CSRF on cookie endpoints | Custom-header requirement (`X-CareerPilot-Request`) + Origin allowlist check on refresh/logout; SameSite=Lax default (strict same-origin in prod), explicit CORS |
| 3 | No browser E2E | Playwright + Chromium, isolated synthetic accounts (random emails), journey/auth/responsive/a11y suites, axe-core |
| 4 | Bundle size | `React.lazy` route splitting; measure before/after |
| 5 | No deployment artifacts | `.env.example` updates (cookie/CSRF vars), CI workflow, deployment docs; `.env` already git-ignored |
| 6 | Rate limiting is in-memory per process | Document (unchanged); fine for single-instance |

## 4. Browser testing gaps

No Playwright installed; responsive/a11y untested in a real browser;
mobile drawer/collapse, dialogs and charts unverified visually.

## 5. Deployment configuration (existing)

No Dockerfile/compose/CI. Backend: uvicorn `app.main:app`, env-driven settings
(`backend/.env`), Atlas verified Phase 4. Frontend: Vite build, `VITE_API_BASE_URL`.
Phase 6 adds: cookie env vars, CI workflow (`.github/workflows/ci.yml`),
deployment guide; no provider lock-in, no live deployment claimed.

## 6. Known AI Lab limitations (unchanged, displayed honestly)

Module IV minimax = backend placeholder (`best_move: null`); Module V inference
has no endpoint; AI Coach returns `sources: []` (no RAG retrieval configured).

## 7. Plan

1. Backend cookie migration + CSRF/Origin checks; update backend auth tests.
2. Frontend client/context migration (no token storage; credentials include).
3. Route lazy-loading + bundle measurement.
4. Playwright install (Chromium), config with dual webServers, suites:
   auth, journey, responsive, a11y(+axe).
5. Full regressions: backend (mocked + real), frontend Vitest, build, preview.
6. CI workflow + docs (`AUTHENTICATION_COOKIE_MIGRATION`, `E2E_TEST_STRATEGY`,
   `PLAYWRIGHT_TEST_REPORT`, `RESPONSIVE_TEST_REPORT`, `ACCESSIBILITY_REVIEW`,
   `PERFORMANCE_REPORT`, `DEPLOYMENT_HARDENING`, `PHASE_6_COMPLETION_REPORT`).

Atlas re-verified reachable at audit time (ping OK via `backend/.env`).
