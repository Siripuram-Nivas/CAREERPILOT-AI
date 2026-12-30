# Phase 11 Operations Guide

## Service restart

```bash
# Docker (target production shape)
docker compose restart backend     # or redeploy the service
# Bare process
python -m uvicorn app.main:app --port 8000   # from backend/, .env loaded automatically
```

On startup: MongoDB ping + index assurance (degraded mode if unreachable),
Chroma opened from its persistent directory (never rebuilt at startup),
config warnings logged for missing JWT secret / LLM key / admin key.

## MongoDB recovery

1. Atlas console: resume cluster if paused; confirm network allowlist includes the host egress IP.
2. Verify: ping + `GET /api/v1/health/ready` → `ready`.
3. Full check: `python backend/scripts/smoke_test.py` (synthetic user) and, in staging, the Playwright suite.
4. If data is suspected lost: restore snapshot to scratch cluster, validate, then switch URI (see `PRODUCTION_DATABASE_SETUP.md`). Never delete production data as part of recovery.

## Chroma restoration

Copy back the backed-up persist directory (store + `tfidf_vectorizer.pkl` together), restart, verify `/api/v1/ai-coach/rag/status` counts (29 docs / 209 chunks baseline) and one grounded coach query. If no backup exists: `python -m app.ai_engine.rag.ingest` rebuilds deterministically from repo sources.

## Code rollback

Redeploy previous image/tag; databases and Chroma volume untouched (see `ROLLBACK_AND_RECOVERY.md`). Verify readiness + smoke after rollback.

## Troubleshooting quick map

| Symptom | Check first |
|---------|-------------|
| `not_ready` + TLS errors | Atlas paused/allowlist (above) |
| Coach always abstains | Chroma volume empty → ingest; or query genuinely out of corpus (by design) |
| Login loops | Cookie flags vs scheme; CORS origin exact-match; CSRF header present (frontend sends it) |
| 429s | `RATE_LIMIT_*` env; per-process counters reset on restart |
| CI green but jobs skipped | `MONGODB_TEST_URI` secret unset — expected, not a pass of those suites |
