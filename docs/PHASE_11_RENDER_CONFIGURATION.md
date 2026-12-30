# Phase 11 Render Configuration Review

Reviewed against current official Render documentation (Blueprint spec + Persistent Disks pages, fetched 2026-12-30). **Status: prepared, not applied** — no Render account/credentials exist here, and creating paid services needs explicit user authorization.

## Why Render (recap)

Docker-native deploys, persistent disks (encrypted, daily snapshots kept 7 days), HTTPS, env secrets, health checks. A disk attaches to **one instance only** and disables zero-downtime deploys (brief swap) — acceptable here and actually required by our single-instance Chroma + in-memory rate limiting.

## Blueprint review (`render.yaml` at repo root, corrected Phase 11)

- Backend: `type: web`, `runtime: docker`, `dockerfilePath: ./backend/Dockerfile`, `dockerContext: ./backend`, `healthCheckPath: /api/v1/health/live` — matches spec fields.
- Disk: `mountPath: /data/chroma` (not in Render's disallowed list), `sizeGB: 5` (can grow, cannot shrink — start small).
- Env: `JWT_SECRET` via `generateValue: true`; `MONGODB_URI`/`CORS_ORIGINS`/`ADMIN_API_KEY` via `sync: false` (prompted at creation, stored by Render — never in git); `COOKIE_SECURE=true`, `COOKIE_SAMESITE=none` for cross-origin frontend.
- Frontend (added Phase 11): `runtime: static`, `rootDir: frontend`, build `npm ci && npm run build`, publish `./dist`, SPA `rewrite /* → /index.html`, `VITE_API_BASE_URL` prompted at creation.
- Staging vs production: use two Blueprint applications (or two service sets) with separate env values + separate Atlas databases; rename services per environment (e.g. `careerpilot-backend-staging`) — names must be unique per workspace.

## Apply procedure (operator, after authorization)

1. Render Dashboard → New → Blueprint → select this repo + `render.yaml`.
2. Fill prompted secrets (Mongo URI to the *staging* database first).
3. Deploy; run `scripts/smoke_test.py` with `BASE_URL` = staging backend URL; browser-check cookie flags.
4. Only then repeat with production database/secrets for the production services.

Costs: deliberately not quoted — check render.com/pricing for the selected plan/disk size at signup time (disk-backed web services are paid plans per Render docs).
