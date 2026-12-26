# Authentication Cookie Migration (Phase 6)

## Before (Phase ≤5)

Login/register/refresh returned `{access_token, refresh_token, …}` in JSON.
The SPA kept the access token in memory and the refresh token in
`sessionStorage`, exchanging it on 401. Any XSS could read the refresh token.

## After (Phase 6)

| Aspect | Now |
|--------|-----|
| Login/register | Access JWT in JSON body; refresh token **only** in `Set-Cookie: cp_refresh_token` (HttpOnly, Path=`/api/v1/auth`, Max-Age=REFRESH_TOKEN_EXPIRE_DAYS, Secure=`COOKIE_SECURE`, SameSite=`COOKIE_SAMESITE` default `lax`) |
| Refresh | `POST /auth/refresh` (no body) reads cookie → hash lookup → expiry → rotation (old marked `rotated`, reuse ⇒ revoke-all) → new access in JSON + new cookie. Raw token never in JSON |
| Logout | Bearer auth (or CSRF header) → version bump + revoke all refresh tokens + `delete_cookie` (same path/flags) |
| CSRF | `X-CareerPilot-Request: 1` custom header required on refresh (and logout when not Bearer-authenticated) + Origin must be in `CORS_ORIGINS` when present → 403 otherwise. Custom headers cannot be sent by cross-origin simple requests without a CORS preflight |
| Frontend | Access token in memory only; **no token storage at all** (local/session storage untouched); every fetch `credentials:'include'`; refresh/logout send the CSRF header; single-flight refresh + retry-once retained |

## Configuration

```env
COOKIE_SECURE=false        # true in HTTPS production (required with SameSite=None)
COOKIE_SAMESITE=lax        # lax = same-site/proxy; none = cross-site (needs Secure)
REFRESH_COOKIE_NAME=cp_refresh_token
REFRESH_TOKEN_EXPIRE_DAYS=7
ACCESS_TOKEN_EXPIRE_MINUTES=15
```

Deployment shapes:
- **Same-origin (recommended):** reverse-proxy `/api/` to the backend; cookie
  is first-party, `SameSite=Lax` (or `Strict`), `Secure` on.
- **Cross-origin dev:** frontend `localhost:5173`, backend `localhost:8000`
  are same-site, so Lax works; CORS origins stay explicit (never `*` with
  credentials — FastAPI config already lists concrete origins).

## Breaking change (intentional)

Clients that parsed `refresh_token` from JSON must migrate to the cookie.
The field was removed from `AuthTokenData`, so it can never leak into a
response by accident. Backend tests were updated to the cookie flow
(`tests/test_phase4_auth.py`), verified again in Playwright (HttpOnly,
invisible to `document.cookie`, rotation on reload, reuse revokes all).

## Residual risks

- XSS can still call APIs with the user's ambient authority while a tab is
  open (inherent to cookie sessions); mitigated by short access lifetime,
  rotation + reuse detection, rate limits, and no unsafe HTML rendering.
- In-memory rate limiting is per-process (documented single-instance limit).
