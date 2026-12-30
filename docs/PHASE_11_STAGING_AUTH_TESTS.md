# Phase 11 Staging Authentication Tests

## Verified locally (production-configuration flags)

`test_secure_cookie_flags_when_configured` (added Phase 11): with
`COOKIE_SECURE=true` + `SameSite=none`, registration returns
`Set-Cookie: cp_refresh_token=…; HttpOnly; Max-Age=604800; Path=/api/v1/auth; SameSite=none; Secure` — asserted exactly. Plus the Phase 6/8 suite: rotation, reuse-revokes-all, expired/invalid handling, CSRF header + Origin rejection, logout clearing — all passing in the mocked backend suite, and Playwright's HttpOnly/rotation/storage assertions passing in-browser.

## Staging checklist (run at first staging deploy — browser step against real HTTPS still pending)

1. Register via UI → DevTools: refresh cookie present, `HttpOnly; Secure; SameSite=<configured>; Path=/api/v1/auth`; `document.cookie` does **not** contain it; session/localStorage contain no token.
2. Reload page → session restored, cookie value **changed** (rotation).
3. Logout → cookie cleared (empty/expired), protected routes redirect to login.
4. Replay the pre-rotation cookie manually (curl with `X-CareerPilot-Request: 1`) → expect reuse detection 401 and all sessions revoked.
5. Cross-origin POST to `/auth/refresh` without the CSRF header → 403.
6. Expired access token → transparent refresh → original request succeeds once.

Steps 1–6 are scripted equivalently in `scripts/smoke_test.py` (API side) and `frontend/e2e/auth.spec.ts` (browser side, against whatever `E2E_BASE_URL` is set).
