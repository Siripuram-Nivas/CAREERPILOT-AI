# Deployment Hardening (Phase 6)

No live deployment was performed in this phase; this document makes the
application deploy-ready with provider-neutral instructions. Nothing here
claims a hosted URL exists.

## Topology options

1. **Same-origin (recommended):** serve the built frontend (`frontend/dist`)
   and reverse-proxy `/api/` to uvicorn. Refresh cookie is first-party:
   `COOKIE_SAMESITE=lax|strict`, `COOKIE_SECURE=true`.
2. **Split origins:** frontend CDN + backend API host. Requires
   `COOKIE_SAMESITE=none`, `COOKIE_SECURE=true`, and backend `CORS_ORIGINS`
   listing the exact frontend origin(s) (never wildcard with credentials).

## Backend

```powershell
cd backend
pip install -r requirements.txt
# .env: MONGODB_URI (Atlas), DATABASE_NAME, JWT_SECRET (strong, required),
#       COOKIE_SECURE=true, COOKIE_SAMESITE=lax|none, CORS_ORIGINS=<frontend origins>
python -m app.database.seed          # idempotent; safe to re-run
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Verify: `GET /api/v1/health` → `healthy/connected` (real ping).

## Frontend

```powershell
cd frontend
npm ci
# .env.local: VITE_API_BASE_URL=https://<same-origin-or-api-host>
npm run build                        # dist/ with route-level code splitting
npm run preview                      # smoke-test the production bundle
```

## Environment variables (complete set)

Backend: `MONGODB_URI`, `DATABASE_NAME`, `MONGODB_SERVER_SELECTION_TIMEOUT_MS`,
`JWT_SECRET`, `JWT_ALGORITHM`, `ACCESS_TOKEN_EXPIRE_MINUTES` (15),
`REFRESH_TOKEN_EXPIRE_DAYS` (7), `COOKIE_SECURE`, `COOKIE_SAMESITE`,
`RATE_LIMIT_*_PER_MINUTE`, `CORS_ORIGINS`, `LOG_LEVEL`, LLM/RAG vars
(`LLM_PROVIDER`, `LLM_API_KEY`, `EMBEDDING_PROVIDER`, `CHROMA_PERSIST_DIRECTORY`),
test-only `MONGODB_TEST_URI`, `MONGODB_TEST_DATABASE_NAME`,
`RUN_MONGODB_INTEGRATION_TESTS`. Frontend: `VITE_API_BASE_URL` only.
See `backend/.env.example` / `frontend/.env.example`. `.env` files are
git-ignored; secrets never live in source or the frontend bundle
(`VITE_*` values are public by design — no credentials there).

## Security checklist (implemented)

HTTPS-ready Secure cookies · HttpOnly refresh tokens (hashed at rest) ·
rotation + reuse revocation · CSRF custom-header + Origin allowlist ·
explicit credentialed CORS · bcrypt-12 · generic login errors · per-endpoint
rate limits (in-memory, single-instance) · structured logs without secrets/
tokens/bodies · safe error envelopes (no stack/driver leaks) · health via
real ping · seed/demo data labelled, no student seeds.

## CI

`.github/workflows/ci.yml`: backend mocked tests; real-MongoDB job gated on
the `MONGODB_TEST_URI` secret (isolated test DB); frontend typecheck+Vitest+
build; Playwright E2E job (secret-gated, seeds isolated DB, uploads report
artifacts). No secrets are printed; when secrets are absent jobs skip green
rather than fail or silently pass against production.

## Troubleshooting

- **Login loops to /login:** check cookie Secure/SameSite vs scheme, CORS
  origin exact match (scheme+host+port), and that `/api/v1/auth` path proxy
  forwards `Set-Cookie`.
- **Refresh 403:** missing `X-CareerPilot-Request` header or Origin not in
  `CORS_ORIGINS`.
- **503s:** MongoDB URI/network (Atlas IP allowlist) — health endpoint says
  `disconnected` honestly; the app never fakes connectivity.
- **429s:** raise `RATE_LIMIT_*` env values for larger cohorts.
