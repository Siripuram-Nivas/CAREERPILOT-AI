# Hosting Provider Comparison (Phase 10)

Based on official documentation fetched 2026-12-30. Prices/free-tier limits are deliberately **not** quoted (they change; check provider pricing pages at selection time).

## Backend candidates (must support: Docker + Python 3.12 + persistent disk + HTTPS + env secrets)

| Provider | Persistent disk | Key constraints (official docs) | Fit |
|----------|-----------------|----------------------------------|-----|
| **Render** | Persistent disks on paid web services; daily snapshots kept 7 days; disk accessible by a single instance only | Attaching a disk prevents zero-downtime deploys (brief swap downtime) and scaling to multiple instances; ephemeral FS otherwise | **Recommended first choice** — Docker-native, disk mount `/data/chroma` matches our compose; single-instance matches in-memory rate limiting + Chroma |
| **Fly.io** | Fly Volumes: NVMe on same host, encrypted at rest, daily snapshots (5 days default, configurable 1–60) | One volume ↔ one Machine; volumes don't replicate (app must sync); ≥2 machines recommended for HA → Chroma replication problem | Good second choice for a single machine; HA would need index-rebuild strategy |
| **Railway** | Volumes on available plans (pay for stored data) attached as directories | Volume lifecycle via CLI/dashboard | Viable; verify current plan/volume limits at signup |
| **Cloud Run (GCP)** | GCS FUSE mounts or ephemeral disks (per-instance, not shared) | Chroma's SQLite/HNSW files on FUSE/network FS is a poor fit; ephemeral disk loses data on instance replacement | Not recommended for this Chroma design without migrating the vector store |

## Frontend candidates (static build + SPA fallback)

Vercel, Netlify, Cloudflare Pages, or Render static sites — all trivially serve `frontend/dist`. Decision driver is cookie topology:
- **Same-site:** frontend + backend under one registrable domain (custom domain + `/api` proxy) → `SameSite=Lax`, simplest CSRF/CORS story.
- **Cross-origin:** `SameSite=None; Secure` + exact `CORS_ORIGINS`; works today (verified locally cross-port), more moving parts.

## Recommendation

**Render (backend Docker + persistent disk) + any static frontend host, ideally behind one custom domain with an `/api` proxy.** It is the only evaluated option where every hard constraint (Docker, single-instance disk, health checks, secrets) is natively satisfied without architectural change. A ready-to-apply blueprint is at `deploy/render.yaml` (unapplied — no account/credentials exist here).
