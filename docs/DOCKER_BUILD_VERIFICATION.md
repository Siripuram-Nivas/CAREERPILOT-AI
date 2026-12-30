# Docker Build Verification (Phase 10)

## Status: NOT VERIFIED locally — Docker is unavailable in this environment

- `docker` CLI: not installed. WSL: unregistered (`REGDB_E_CLASSNOTREG`), so Docker Desktop cannot run here.
- Therefore **no image was built and no container was run in Phase 10**. Any claim otherwise would be fabricated.
- Verification path that does exist: the CI `docker` job (`.github/workflows/ci.yml`) builds both images on GitHub runners and smoke-checks backend liveness — it runs on the next push/PR. Until that job is green, treat builds as unverified.

## Static review performed instead

Backend (`backend/Dockerfile`): `python:3.12-slim` (the verified runtime), deps installed before source copy (layer caching), non-root `app` user, `/data/chroma` volume dir pre-created and chowned, `HEALTHCHECK` hits `/health/live`, no secrets in layers (runtime env only), port 8000.
Frontend (`frontend/Dockerfile`): `node:22-alpine` build (`npm ci` lockfile-exact, `VITE_API_BASE_URL` build-arg — public value only), `nginxinc/nginx-unprivileged` runtime (non-root, port 8080), SPA fallback + immutable asset caching in `nginx.conf`.
Compose: backend env from `backend/.env` (never committed), named Chroma volume, frontend depends on backend health; no credentials in the compose file itself.
`.dockerignore` files exclude `.env`, node_modules, dist, test artifacts, and the local Chroma data from both build contexts.

## Commands for the first Docker host

```bash
docker build -t careerpilot-backend ./backend
docker build --build-arg VITE_API_BASE_URL=https://<api-host> -t careerpilot-frontend ./frontend
docker compose up --build
curl http://127.0.0.1:8000/api/v1/health/ready
python backend/scripts/smoke_test.py   # BASE_URL=http://127.0.0.1:8000
```

Expected first-boot behavior: backend starts degraded if MongoDB unreachable, healthy once Atlas is reachable; Chroma volume starts empty until ingestion is run inside the container (`python -m app.ai_engine.rag.ingest` with the volume mounted).
