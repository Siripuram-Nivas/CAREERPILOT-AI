# CareerPilot AI — Authentication Design (Phase 2)

## 1. Scope

Phase 2 replaces all Phase 1 placeholder authentication with a real
implementation built on MongoDB, `bcrypt` and signed JWTs:

| Requirement | Implementation |
|-------------|----------------|
| Registration with validation + unique email | `POST /api/v1/auth/register` |
| Login with credential verification | `POST /api/v1/auth/login` |
| Reusable current-user dependency | `app/core/dependencies.py::get_current_user` |
| Honest logout / revocation | `POST /api/v1/auth/logout` (token version bump) |
| Current user endpoint | `GET /api/v1/auth/me` |
| No hardcoded JWT secret | `app/core/config.py` + `app/core/security.py` |
| No plaintext/hash leakage | Serializers + logging policy |

## 2. Components

| File | Responsibility |
|------|----------------|
| `app/core/config.py` | Environment-driven settings (`MONGODB_URI`, `DATABASE_NAME`, `JWT_SECRET`, `JWT_ALGORITHM`, `ACCESS_TOKEN_EXPIRE_MINUTES`, `CORS_ORIGINS`, `LOG_LEVEL`) |
| `app/core/security.py` | bcrypt hashing/verification, `authenticate_user`, JWT create/decode, email normalization, JWT secret resolution |
| `app/core/dependencies.py` | `HTTPBearer` scheme, `get_current_user`, `public_user` safe serializer |
| `app/schemas/auth.py` | Pydantic request/response models and validation (`RegisterRequest`, `LoginRequest`, `UserOut`, `AuthTokenData`, `MeData`) |
| `app/api/v1/auth.py` | Register / login / logout / me endpoints |
| `app/main.py` | Consistent error envelopes, 401/403/422/503 handlers, request logging |

## 3. Password Storage

- **Algorithm:** bcrypt via the already-installed `bcrypt` 5.1.0 package
  (no `passlib` dependency added).
- **Cost factor:** 12 rounds (`BCRYPT_ROUNDS = 12`).
- **72-byte limit:** bcrypt only reads the first 72 bytes. Registration rejects
  passwords longer than 72 UTF-8 bytes with a validation error rather than
  silently truncating. Login rejects overlong input without raising.
- **Salting:** handled by bcrypt (`bcrypt.gensalt`), so identical passwords
  produce different hashes.
- **Malformed hashes:** `verify_password` returns `False` instead of raising.
- **Storage:** only `users.password_hash` is stored. No plaintext password is
  ever stored, returned, or logged.
- **Timing equalization:** when an email does not exist, `authenticate_user`
  still runs a bcrypt verification against a cached dummy hash so unknown
  accounts and wrong passwords take similar time.

## 4. Registration — `POST /api/v1/auth/register`

**Request body** (`RegisterRequest`, `extra="forbid"`):

```json
{
  "full_name": "Asha Student",
  "email": "Asha.Student@Example.COM",
  "password": "SecurePass123",
  "confirm_password": "SecurePass123",
  "college": "Example Institute of Technology",
  "education_level": "undergrad",
  "academic_branch": "CSE"
}
```

Validation rules:

- `full_name`: required, whitespace-collapsed, 1–100 characters.
- `email`: trimmed, lowercased, length ≤ 254, regex-validated. Duplicate checks
  are therefore case-insensitive.
- `password`: 8–72 bytes, at least one letter and one digit. `confirm_password`
  is optional; when supplied it must match.
- `college`, `education_level`, `academic_branch`: optional initial profile
  values.
- Unknown fields are rejected with `422` (e.g. attempting to set `role`).

Flow:

1. Normalize email and check `db.users.find_one({"email": email})` → `409` if
   it already exists.
2. Hash the password with bcrypt and build the user document with a new
   `ObjectId`, `is_active: true`, `jwt_token_version: 0`, UTC `created_at` /
   `updated_at`.
3. Insert the user. The unique index `idx_users_email_unique` is the final
   authority: a concurrent duplicate raises `DuplicateKeyError`, mapped to
   `409`.
4. Create the associated `student_profiles` document via
   `create_profile_for_user` (`user_id` = the new user `ObjectId`,
   `email`, `full_name`, optional college/level/branch, defaults for lists).
   If profile creation fails, the user is deleted (compensating rollback) and
   a generic `500` is returned — an account is never left without its 1:1
   profile.
5. Issue a JWT (`jwt_token_version = 0`) and return `201`:

```json
{
  "success": true,
  "data": {
    "access_token": "<jwt>",
    "token_type": "bearer",
    "expires_in": 1440,
    "user": {
      "id": "674...",
      "email": "asha.student@example.com",
      "full_name": "Asha Student",
      "is_active": true,
      "created_at": "2026-12-26T10:00:00Z"
    },
    "profile_created": true
  },
  "message": "User registered successfully"
}
```

> Note: `contract` in `API_SPECIFICATION.md` listed a 201 response without a
> token, but also noted the client may use it; returning a token alongside the
> user enables immediate authenticated use while the client can also call
> `/login`. Register response never contains `password_hash`, the plaintext
> password, `_id`, or `jwt_token_version`.

## 5. Login — `POST /api/v1/auth/login`

**Request:** `{ "email": "...", "password": "..." }`

1. Normalize the email.
2. `authenticate_user` loads the user and verifies the password with bcrypt.
3. Unknown account, wrong password, or inactive account all return the same
   generic response:

```json
{
  "success": false,
  "error": { "code": "ERR_UNAUTHORIZED", "message": "Incorrect email or password" }
}
```

with status `401` and `WWW-Authenticate: Bearer`. Account existence is never
disclosed.

4. On success, issue a JWT and return:

```json
{
  "success": true,
  "data": {
    "access_token": "<jwt>",
    "token_type": "bearer",
    "expires_in": 1440,
    "user": { "id": "674...", "email": "...", "full_name": "...", "is_active": true, "created_at": "..." }
  },
  "message": "Login successful"
}
```

## 6. JWT Design

Access tokens are signed JWTs (`HS256` by default, configurable with
`JWT_ALGORITHM`). Claims:

| Claim | Meaning |
|-------|---------|
| `sub` | User's MongoDB `_id` as a 24-hex string |
| `email` | Normalized email (convenience claim; not used for authorization) |
| `ver` | `users.jwt_token_version` at issue time, for real revocation |
| `type` | Always `"access"`; tokens with another type are rejected |
| `jti` | Random UUID hex; makes every token unique |
| `iat` | Issued-at (UTC) |
| `exp` | Expiry (UTC); default lifetime `ACCESS_TOKEN_EXPIRE_MINUTES=1440` (24 h) |

`decode_access_token` uses PyJWT with:

- the configured algorithm only (prevents algorithm confusion),
- signature and expiry verification,
- required claims `exp` and `sub`,
- `type == "access"` enforcement.

### Secret configuration

- `JWT_SECRET` has **no hardcoded default** in `config.py`.
- If the environment does not set `JWT_SECRET`, `get_jwt_secret()` generates an
  ephemeral random secret (`secrets.token_urlsafe(48)`) for the process and
  logs a warning once. Tokens then stop working after a restart. This is a
  development convenience only.
- Production **must** set `JWT_SECRET` (see `backend/.env.example`; example
  generator command is in the file).
- The secret is never logged or returned by any endpoint.

## 7. Current-User Dependency

`get_current_user` in `app/core/dependencies.py` is the single source of truth
for identity across all protected routes. It uses
`HTTPBearer(auto_error=False)` so missing credentials get a consistent error
envelope.

Checks, in order:

| Condition | Result |
|-----------|--------|
| No `Authorization` header / empty Bearer token | `401 ERR_UNAUTHORIZED` `"Not authenticated"` |
| Non-Bearer scheme | `401` `"Invalid authentication scheme"` |
| Bad signature, malformed, wrong `type`, expired | `401` `"Invalid or expired token"` |
| `sub` is not a valid `ObjectId` | `401` `"Invalid or expired token"` |
| User no longer exists | `401` `"Invalid or expired token"` |
| `is_active` is false | `403 ERR_FORBIDDEN` `"Account is inactive"` |
| `ver` claim does not equal `users.jwt_token_version` | `401` `"Token has been revoked"` |
| Otherwise | returns the raw user document (with `_id`) for internal use |

401 responses include `WWW-Authenticate: Bearer`.

**Ownership rule:** protected route handlers use `current_user["_id"]` for
every database filter. They never accept `user_id`, `student_id` or `email`
from request bodies or query strings to determine identity. Client-supplied
identity fields are either rejected (`ProfileUpdate` uses `extra="forbid"`) or
ignored (recommendation/assessment/progress request models).

`public_user(user)` builds the only user representation returned to clients:
`id`, `email`, `full_name`, `is_active`, `created_at`. It never includes
`password_hash`, `jwt_token_version` or raw `_id`.

## 8. Logout and Revocation — `POST /api/v1/auth/logout`

Stateless JWTs cannot be "logged out" on their own, so this implementation
does **not** make that claim. Instead:

1. Every token carries `ver` (the user's `jwt_token_version` at issue time).
2. Logout requires a valid Bearer token, then atomically increments
   `users.jwt_token_version` (`$inc: {"jwt_token_version": 1}`) in MongoDB.
3. `get_current_user` compares the token's `ver` to the current database value
   on every request. Any mismatch is rejected with `401 "Token has been revoked"`.

Consequences (intentional and documented):

- Logout revokes **all** outstanding access tokens for the user (all sessions /
  devices), not only the presented token. This is the standard trade-off when
  avoiding a server-side token blocklist/denylist.
- The presented token stops working immediately after the version bump,
  including for the response window of the same request.
- Logging in again issues a token with the new version; old tokens remain
  invalid.
- Tokens already expire after `ACCESS_TOKEN_EXPIRE_MINUTES`.

Response:

```json
{
  "success": true,
  "data": { "message": "Logged out successfully", "tokens_revoked": true },
  "message": "Logged out successfully"
}
```

## 9. Current User — `GET /api/v1/auth/me`

Requires a valid Bearer token. Returns the safe user object plus the student's
own profile (or `null` if it is missing):

```json
{
  "success": true,
  "data": {
    "user": { "id": "674...", "email": "asha.student@example.com", "full_name": "Asha Student", "is_active": true, "created_at": "..." },
    "profile": { "id": "...", "user_id": "674...", "...": "..." }
  }
}
```

## 10. Error Envelopes

All API errors (including auth) use one shape:

```json
{ "success": false, "error": { "code": "ERR_...", "message": "Human readable", "details": [] } }
```

| Status | Code | Typical cause |
|--------|------|---------------|
| 400 | `ERR_BAD_REQUEST` | Missing/invalid business input |
| 401 | `ERR_UNAUTHORIZED` | Missing/invalid/expired/revoked credentials; bad login |
| 403 | `ERR_FORBIDDEN` | Inactive account |
| 404 | `ERR_NOT_FOUND` | Unknown career or resource not owned by caller |
| 409 | `ERR_CONFLICT` | Duplicate email |
| 422 | `ERR_VALIDATION` | Pydantic validation failure (`details` lists fields) |
| 503 | `ERR_DATABASE_UNAVAILABLE` | MongoDB unreachable (`PyMongoError`) |

`details` is only included when relevant; raw Python exceptions, tracebacks,
stack traces and MongoDB error strings are never sent to clients.

## 11. Logging Policy

- Request middleware logs: `request_id`, method, path, status, duration.
- Auth logs record outcome and internal `user_id` only.
- Passwords, `password_hash`, JWTs, `Authorization` headers and request bodies
  are never logged.
- Middleware accepts/propagates `X-Request-ID` for correlation.

## 12. Environment Configuration

| Variable | Default | Notes |
|----------|---------|-------|
| `MONGODB_URI` | `mongodb://localhost:27017` | Local or Atlas connection string |
| `DATABASE_NAME` | `careerpilot` | Database used for all collections |
| `MONGODB_SERVER_SELECTION_TIMEOUT_MS` | `3000` | Fast failure for health/degraded mode |
| `JWT_SECRET` | *(empty)* | **Required in production**; empty → ephemeral secret + warning |
| `JWT_ALGORITHM` | `HS256` | Must be an HMAC algorithm |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `1440` | Token lifetime |
| `CORS_ORIGINS` | `http://localhost:5173,http://localhost:3000` | Comma-separated |
| `LOG_LEVEL` | `INFO` | Root log level |

## 13. Threat Model and Known Limitations

Covered: password cracking cost (bcrypt-12), duplicate registration races
(unique index + rollback), credential enumeration on login (generic errors),
token tampering/expiry (signature + PyJWT checks), revoked/inactive accounts, IDOR
on profile/data routes (JWT-only ownership filters), secret non-disclosure.

Not yet implemented (documented for future phases):

- Refresh tokens and per-token revocation/denylist (logout currently revokes
  all tokens via version bump).
- Rate limiting / brute-force lockout on login (API spec mentions rate limits;
  not implemented in Phase 2).
- Password reset, email verification, MFA.
- Rotation of `jwt_token_version` on password change (recommended when password
  change is added).
- HTTPS termination (deployment responsibility; tokens must travel over TLS).
