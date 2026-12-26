# Production Security Review (Phase 8)

Scope: practical code/config review (no penetration test or certification is
claimed). Evidence: backend/frontend test suites + Playwright + live smoke.

## Authentication/session — PASS with notes

- Refresh token: HttpOnly, Path=`/api/v1/auth`, hashed (SHA-256) at rest,
  rotation with reuse-revokes-all, `Max-Age` matches server expiry; JSON never
  contains it (tested). Access tokens 15 min, `ver`-checked per request.
- `COOKIE_SECURE` must be `true` in HTTPS prod (env-gated; dev default false
  is documented loudly in startup logs). `SameSite` configurable; Lax default.
- CSRF: custom-header requirement + Origin allowlist on refresh/logout.
- Logout revokes all sessions (version bump + refresh revoke + cookie clear).

## API/input — PASS

- Pydantic validation everywhere (`extra=forbid` on identity-bearing models);
  ownership from JWT subject only (cross-user tests in suites).
- Rate limits: auth 10/min (IP+email), refresh 20/min, assessment/AI 20/min
  per user — in-memory per-process (documented single-instance limitation).
- Error envelopes hide internals (503 for DB, generic 500, no stack traces).
- Admin ingestion: disabled unless `ADMIN_API_KEY` set; constant-shape 403s.

## Secrets — PASS

- `.env` git-ignored (root + backend), `.env.example` placeholders only,
  no URI/key material in docs/code/tests (grep-verified Phase 7/8), JWT
  secret has no default, Dockerfiles accept env at runtime (nothing baked),
  frontend bundle contains only the public API URL var.
- Logs: request_id/method/path/status/duration + safe AI fields; no tokens,
  passwords, connection strings, or chat content (query text not logged).

## AI/RAG — PASS with documented residuals

- Retrieved text treated as untrusted data (delimiters + system instruction);
  scores/task state are deterministic-only; sources are genuine index hits;
  insufficient-evidence abstention; ingestion excludes private data and
  filters credential-looking lines. Residual: extractive mode can quote a
  malicious drop-in document's sentences (admin-only ingestion mitigates).

## Residual risks / operator actions

1. Set `COOKIE_SECURE=true` + strong `JWT_SECRET` + restricted Atlas network
   access at deploy time (cannot be verified from this environment).
2. Single-instance rate limiting resets on restart and doesn't scale out.
3. No WAF/HTML sanitization layer needed today (no dangerouslySetInnerHTML);
   keep it that way.
4. Dependency CVEs: pinned versions from Phase 4–7; run `pip-audit`/`npm audit`
   in CI periodically (not part of this phase's executed checks).
