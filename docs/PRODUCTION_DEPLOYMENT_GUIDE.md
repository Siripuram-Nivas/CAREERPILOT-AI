# Production Deployment Guide (provider-neutral)

No deployment was executed in Phase 8 (no provider/credentials configured).
This guide is the complete, tested-locally procedure an operator follows on
their chosen host. **Do not claim a live URL until every step below passes.**

## 1. Prepare secrets (hosting env, never in images/repo)

Backend: `MONGODB_URI`, `DATABASE_NAME=careerpilot`, `JWT_SECRET` (long random;
generate: `python -c "import secrets; print(secrets.token_urlsafe(48))"`),
`COOKIE_SECURE=true`, `COOKIE_SAMESITE=lax` (same-origin) or `none`
(cross-site), `CORS_ORIGINS=<exact frontend origin(s)>`, optional
`ADMIN_API_KEY`, `LLM_PROVIDER`/`LLM_API_KEY`/`LLM_MODEL` (optional),
`CHROMA_PERSIST_DIRECTORY=/data/chroma` (persistent volume).

## 2. Backend (Docker recommended)

```bash
docker build -t careerpilot-backend ./backend
docker run -d --env-file backend/.env -v chroma_data:/data/chroma -p 8000:8000 careerpilot-backend
```

Or without Docker (Python 3.12 venv): `pip install -r requirements.txt`,
seed, ingest, `uvicorn app.main:app --host 0.0.0.0 --port 8000` behind your
reverse proxy. Docker build was **not** executed in Phase 8 (Docker absent
in the dev environment) — first operator action on a Docker host is to build
and run the smoke suite (§6) before announcing availability.

## 3. Frontend

```bash
docker build --build-arg VITE_API_BASE_URL=https://api.example.com -t careerpilot-frontend ./frontend
```

Serve `dist/` statically (bundled nginx Dockerfile included, SPA fallback,
immutable asset caching). Same-origin deployments should proxy `/api/` to the
backend and set `VITE_API_BASE_URL` empty/same-origin.

## 4. Database (Atlas)

Create a dedicated app user (readWrite on `careerpilot` only), restrict
network access (host IPs/VPC), enable TLS (SRV URI enforces it), enable
scheduled backups (see MONGODB_PRODUCTION_CONFIGURATION.md), then run seed +
ingest once.

## 5. Verify (required before calling it live)

```powershell
$env:BASE_URL="https://<your-host>"
python backend/scripts/smoke_test.py     # 18 checks incl. cookie/refresh/logout
python backend/scripts/verify_llm.py     # honest LLM status (extractive is fine)
```

Plus: browser login at the public URL, confirm Secure cookie flags via
DevTools, confirm `/api/v1/health/ready` = ready with vector_store available.

## 6. Rollback

See `ROLLBACK_PROCEDURE.md`. Chroma volume and MongoDB data are untouched by
app-image rollbacks (code-only), which is the safe default.
