# Staging Deployment Guide

Status: **no staging environment exists yet** (no provider account/credentials in this environment). This is the exact procedure to create one; nothing here has been executed against a cloud host.

## 1. Provision (operator)

1. Create the hosting account/service (recommended: Render — see `HOSTING_PROVIDER_COMPARISON.md`).
2. Backend: Docker web service from `backend/Dockerfile` (or blueprint `deploy/render.yaml`), persistent disk mounted at `/data/chroma`, env from the staging column of `ENVIRONMENT_CONFIGURATION.md` with **fresh** `JWT_SECRET` and a **staging** Atlas database (`careerpilot_staging`) + dedicated staging DB user.
3. Frontend: static build with `VITE_API_BASE_URL=https://<staging-backend>` (or same-origin proxy → then empty/same-origin), HTTPS on.
4. Atlas network access: allowlist the host's egress.

## 2. First boot sequence

```bash
# inside staging backend (shell/console or one-off job):
python -m app.database.seed                 # 18 skills + 3 careers, indexes
python -m app.ai_engine.rag.ingest          # Chroma index on the persistent disk
python scripts/verify_llm.py                # expect UNVERIFIED unless a key is set
BASE_URL=https://<staging-backend> python scripts/smoke_test.py
```

## 3. Browser verification (staging)

Run the Playwright suite against staging by setting `E2E_BASE_URL=https://<staging-frontend>` (register a synthetic `staging.*` account — Playwright helpers already randomize emails), then manually confirm cookie flags in DevTools per `PRODUCTION_AUTHENTICATION_VERIFICATION.md`.

## 4. Promotion criteria

Staging is promotable when: smoke 18/18, Playwright green against staging, `/health/ready` shows DB+vector available, and a restore-drill record exists. Only then follow `PRODUCTION_DEPLOYMENT_GUIDE.md` for production with **separate** secrets/database.
