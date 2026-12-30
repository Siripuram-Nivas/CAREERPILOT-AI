# Phase 10 Deployment Assessment

Date: 2026-12-30. Inspected: both Dockerfiles, compose, CI, configs, cookies/CORS, health endpoints, RAG/Chroma, env examples, README, runtime availability.

## Existing infrastructure

- **No hosting provider is configured.** No provider CLI (vercel/fly/render/railway/aws/gcloud/az) and no provider credentials exist in this environment (checked by name only). No deployment URL exists or is claimed.
- **Docker is unavailable here:** `docker` not installed and WSL is unregistered (`Wsl/CallMsi/Install/REGDB_E_CLASSNOTREG`). Images are prepared but **builds are unverified locally**; the CI `docker` job builds both images and smoke-checks backend liveness on GitHub runners.
- **MongoDB Atlas: currently unreachable.** Verified healthy 2026-12-26/27 (ping, seed, indexes, real tests). On 2026-12-30 every shard fails TLS handshake (`TLSV1_ALERT_INTERNAL_ERROR`, ServerSelectionTimeoutError after retries) — consistent with a paused/stopped free-tier cluster. Operator action: resume the cluster in the Atlas console. Until then the app correctly reports `degraded/disconnected` and safe 503s; real-DB tests skip/fail at ping, never fabricated.
- **Chroma:** persistent local store (29 docs/209 chunks) verified readable during the readiness probe even while MongoDB was down.

## Hosting requirements (derived from the app)

| Need | Requirement |
|------|-------------|
| Frontend | Static build + SPA fallback + HTTPS; `VITE_API_BASE_URL` at build time |
| Backend | Python **3.12** (3.15 cannot install chromadb deps — verified), ≥512 MB RAM (Chroma+TF-IDF in-process), Docker support preferred |
| Database | MongoDB Atlas (existing), dedicated prod user, restricted network |
| Vector store | **Persistent disk required** (single instance only); ephemeral hosts must mount a volume or rebuild index on deploy |
| Auth cookies | Same-site preferred (proxy) or cross-site `SameSite=None; Secure` with exact CORS origins |
| Rate limiting | In-memory per-process → single backend instance unless Redis added later |

## Proposed architecture (provider-neutral, recommended shape)

Static frontend (any static host) → HTTPS → single-instance Docker backend → Atlas + Chroma volume. Render (Docker + persistent disk, single instance — matches all constraints) is the recommended first target; Fly.io (volume per machine) is the close alternative. Details and official-doc citations: `HOSTING_PROVIDER_COMPARISON.md`. A `deploy/render.yaml` blueprint is provided unapplied.

## Security/deployment blockers

1. Atlas cluster paused/unreachable (operator: resume + allowlist + dedicated prod user + backups).
2. No provider account/credentials supplied — deployment cannot be executed from here.
3. Docker unavailable locally — image builds delegated to CI (first push/PR triggers them).
4. Production secrets must be created fresh (JWT, DB user) — dev `.env` values are never reused.
