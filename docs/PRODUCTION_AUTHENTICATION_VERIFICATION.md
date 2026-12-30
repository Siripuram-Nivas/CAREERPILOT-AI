# Production Authentication Verification

## Verified locally (Phase 6–8, re-run Phase 10)

- Cookie flags with production settings (`COOKIE_SECURE=true`, `SameSite=none`):
  `Set-Cookie: cp_refresh_token=…; HttpOnly; Max-Age=604800; Path=/api/v1/auth; SameSite=none; Secure`
  — asserted by `test_phase8_ops.py::test_secure_cookie_flags_when_configured`.
- HttpOnly invisibility to JS, rotation on reload, reuse→revoke-all, logout
  clearing: Playwright `auth.spec.ts` (13-test suite green in Phase 8; code paths unchanged since).
- CSRF: missing `X-CareerPilot-Request` → 403; disallowed Origin → 403 (backend tests).
- CORS: explicit origins only, credentials enabled, preflight allows the CSRF header (bug found+fixed Phase 6).

## Production configuration required

| Setting | Same-origin (recommended) | Cross-origin |
|---------|----------------------------|--------------|
| `COOKIE_SECURE` | `true` | `true` (mandatory) |
| `COOKIE_SAMESITE` | `lax` or `strict` | `none` |
| `CORS_ORIGINS` | frontend origin(s) | exact frontend origin(s), never `*` |
| Cookie Path | `/api/v1/auth` (built-in) | same |

## Not verified (requires the real deployment)

Browser behavior against the deployed HTTPS origins (cookie acceptance,
preflight with the production Origin, refresh across the real proxy). The
acceptance check at deploy time: register → login → reload (rotation) →
logout, inspecting `Set-Cookie` flags in DevTools against the table above.
These flows are scripted in `backend/scripts/smoke_test.py` (steps: register,
HttpOnly cookie, refresh rotation, logout) for the API side.
