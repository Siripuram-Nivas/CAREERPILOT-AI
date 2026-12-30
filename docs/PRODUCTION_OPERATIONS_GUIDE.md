# Production Operations Guide

## Health endpoints

| Endpoint | Meaning | Alert when |
|----------|---------|-----------|
| `GET /api/v1/health/live` | Process up (no deps) | non-200 |
| `GET /api/v1/health/ready` | MongoDB connected + vector-store/LLM status reported | `status != ready` sustained |
| `GET /api/v1/health` | Legacy combined check (same ping) | `degraded` sustained |

Restart policy: restart the backend container/process; it re-pings MongoDB,
re-ensures indexes (idempotent), and reloads the Chroma store from its volume.
No data loss on restart (Mongo Atlas + Chroma volume are external).

## Logs

Structured JSON-ish lines already emitted by middleware (request_id, method,
path, status, duration) + component logs (auth outcomes, RAG counts/durations).
Never logged: passwords, tokens, URIs, API keys, chat text. Ship stdout to the
host's log retention (7–30 days typical); no aggregator is wired in-repo.
Alert on: 5xx rate spikes, readiness flapping, `database error category=ServerSelectionTimeoutError` bursts.

## Common failures

| Symptom | Likely cause | Action |
|---------|--------------|--------|
| Readiness `not_ready`, TLS handshake errors | Atlas paused/network allowlist | Resume cluster / fix allowlist (PRODUCTION_DATABASE_SETUP.md) |
| 503s with healthy liveness | Mongo unreachable (by design) | As above; app degrades safely, no fake data |
| Coach `insufficient_evidence` everywhere | Chroma volume empty/missing pickle | Check volume mount; re-run ingestion |
| Login loops | Cookie flags vs scheme (Secure on http, SameSite mismatch) | PRODUCTION_AUTHENTICATION_VERIFICATION.md table |
| 429s | Rate limits (per-process) | Raise `RATE_LIMIT_*` env; restart resets counters |
| Refresh 403 | Missing CSRF header or Origin not allowlisted | Frontend-updated clients only; check CORS_ORIGINS |

## Routine ops

- Weekly: check `/health/ready`, disk usage of Chroma volume, Atlas backup status.
- Per release: CI green → staging smoke → promote (CI_CD_GUIDE.md).
- Per incident: capture request_id from logs, correlate by endpoint/status only (no payloads needed).
