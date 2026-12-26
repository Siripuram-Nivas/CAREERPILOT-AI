# Authentication Security (Phase 4 update)

Supersedes the token-lifetime parts of `AUTHENTICATION_DESIGN.md`; the rest
(password storage, JWT claims, error envelopes, logging policy) is unchanged.

## 1. Token model

| Token | Lifetime (env) | Form | Storage |
|-------|----------------|------|---------|
| Access | `ACCESS_TOKEN_EXPIRE_MINUTES` (default **15**, was 1440) | Signed JWT (`sub/email/ver/type=access/jti/iat/exp`) | Stateless; validated per request incl. `ver` vs `users.jwt_token_version` |
| Refresh | `REFRESH_TOKEN_EXPIRE_DAYS` (default **7**) | Opaque `secrets.token_urlsafe(48)` | **SHA-256 hash only** in `refresh_tokens` `{token_hash (unique), user_id, family_id, status, expires_at, rotated_to_hash, timestamps}` |

Plaintext refresh tokens exist only in the login/register/refresh response.
`token_hash`/`rotated_to_hash` are stripped by the document serializer.

## 2. Flows

- **Register/login** → `{access_token, refresh_token, expires_in (min),
  refresh_expires_in (days), user}` (additive fields; Phase 2 keys unchanged).
- **`POST /api/v1/auth/refresh` {refresh_token}** → rotates: presented token
  marked `rotated` (with `rotated_to_hash`), new refresh token in the same
  `family_id` + fresh access token returned. Single-use enforced.
- **Reuse detection**: presenting a `rotated`/`revoked` token revokes **all**
  of the user's refresh tokens and returns
  `401 "Refresh token reuse detected; all sessions revoked"`.
  Expired → `401 "Refresh token expired"`; unknown → `401 "Invalid refresh token"`;
  inactive/missing user → all tokens revoked + generic `401`.
- **`POST /api/v1/auth/logout`** → bumps `jwt_token_version` (kills all access
  tokens immediately, Phase 2 behavior) **and** revokes all refresh tokens.
- Note: refresh revocation alone does not instantly kill already-issued
  access tokens — they expire within 15 minutes or at logout/version bump.

## 3. Rate limiting (in-memory, single-instance)

`app/core/rate_limit.py`: fixed-window (60 s) counters in process memory.
Limits are **per-process** — horizontal scaling would need a shared store;
documented limitation, no Redis dependency added.

| Limit (env) | Default | Key scope | Endpoints |
|-------------|---------|-----------|-----------|
| `RATE_LIMIT_AUTH_PER_MINUTE` | 10 | client IP + email | register, login |
| `RATE_LIMIT_REFRESH_PER_MINUTE` | 20 | client IP + token-hash prefix | refresh |
| `RATE_LIMIT_ASSESSMENT_PER_MINUTE` | 20 | user id | assessment submit/adaptive |
| `RATE_LIMIT_AI_PER_MINUTE` | 20 | user id + endpoint | recommendations generate, roadmap generate |

Exceeded → `429 ERR_RATE_LIMITED` ("Too many requests…") + `Retry-After: 60`,
using the standard error envelope. Keys are scoped so ordinary legitimate
flows (different emails/users) do not starve each other; tokens/passwords are
never put in keys beyond a 12-char hash prefix, and nothing sensitive is logged.

## 4. Configuration

Secrets stay in environment variables (`backend/.env`, git-ignored;
`JWT_SECRET` has no default — ephemeral-secret fallback + warning as before).
No tokens, passwords, Authorization headers, or MongoDB URIs are logged or
returned outside the token fields themselves.

## 5. Tests

`tests/test_phase4_auth.py`: short access lifetime (exp−iat ≈ 900 s), hash-only
storage, rotation + reuse-revokes-all, invalid/expired refresh, logout
revocation, login rate-limit → 429 envelope.
