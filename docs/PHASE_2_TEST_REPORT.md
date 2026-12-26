# CareerPilot AI — Phase 2 Test Report

Date: 2026-12-26
Environment: Windows 11, Python 3.15, no reachable MongoDB server (real ping
failed — see `PHASE_2_ASSESSMENT.md` §2), no `backend/.env`.

## 1. Headline result

```
57 tests collected
53 passed (isolated unit/mocked tests)
4 skipped  (real MongoDB integration tests — opt-in and blocked, no server)
11 warnings (upstream deprecations only)
```

## 2. Test layers and honesty about coverage

| Layer | Where | DB used | What it proves |
|-------|-------|---------|----------------|
| Unit (no DB) | `tests/test_security.py` (9) | none | bcrypt hashing/verification, JWT claims, expiry, tampering, email normalization |
| API + mocked DB | `tests/test_auth.py` (15), `test_profile.py` (13), `test_careers_seed.py` (11), `test_ownership.py` (5) | `tests/fake_mongo.py` (in-memory fake implementing `$set`/`$inc`/`$setOnInsert`, unique-index checks, bulk upserts, dotted paths) injected via `dependency_overrides[get_db]` | HTTP behavior, validation, ownership filters, completion math, seed idempotency logic, health ping semantics |
| Real MongoDB integration | `tests/test_real_mongodb_integration.py` (4) | real MongoDB (opt-in, isolated `careerpilot_test_*` DB, dropped after each test) | Real index creation, unique enforcement, upserts, register→login→profile→logout persistence |

The fake database is **test-only infrastructure**. The application code only
ever talks to real MongoDB through Motor/PyMongo; no code path substitutes the
fake. Passing mocked tests is never claimed as proof of real MongoDB behavior —
that is exactly what the 4 skipped tests are for.

## 3. Command and output

```powershell
cd backend
python -m pytest tests -q
```

Result: `53 passed, 4 skipped, 11 warnings in ~10s`.

## 4. Coverage by area

### Authentication (`test_auth.py`, `test_security.py`)
- Register: success creates user + exactly one linked profile; email
  normalized (trim/lowercase); bcrypt hash stored, never plaintext; response
  contains no `password_hash`/password/`jwt_token_version`.
- Duplicate email (case-insensitive) → `409 ERR_CONFLICT`; only one user/profile.
- Invalid email, weak passwords (short / no digit / no letter / whitespace),
  missing fields, `confirm_password` mismatch, extra fields → `422`.
- Login: success returns a decodable JWT with `sub` = user id; wrong password
  and unknown account return the *identical* generic `401`.
- Inactive user: login → `401`; existing token → `403`.
- `/me`: no header / garbage token / wrong scheme / empty bearer → `401` with
  `WWW-Authenticate: Bearer`; expired token → `401 "Invalid or expired token"`.
- Logout: token works before, `401 "Token has been revoked"` after;
  `jwt_token_version` incremented to 1; re-login issues a new working token.
  Logout without auth → `401`.
- Profile-creation failure during registration → `500 ERR_INTERNAL` and the
  user is rolled back (0 users, 0 profiles); no exception text leaked.
- Security primitives: salted hashes differ, >72-byte passwords rejected,
  malformed hashes return `False`, wrong `type` claim rejected.

### Student profile (`test_profile.py`)
- Registration-created profile retrievable with JWT; `_id` absent, `user_id` correct.
- All profile endpoints require auth (`401`).
- PUT persists all fields incl. list de-duplication, skill-id normalization
  (`"Node JS"` → `node-js`), `full_name` sync to `users`.
- PUT/PATCH partial updates: omitted and explicit-`null` fields are *not*
  wiped; `created_at` preserved.
- Invalid proficiency level, malformed/duplicate skill ids, non-string levels →
  `422`, nothing persisted.
- Field validation: hours/year ranges, blank strings, non-string list entries,
  `javascript:` project links rejected.
- Client-supplied `user_id`/`email`/`_id` in body → `422`.
- Completion: 17% after registration (2/12), 50% after partial fill, 100% when
  complete; service edge cases (no profile, 0 hours → 92%).
- Missing profile → `404` on GET, completion still `200`, PATCH recreates it.
- Cross-user: Alice/Bob each see only their own profile; impersonation attempts `422`.
- Legacy `/api/v1/users/*` aliases require auth and work.

### Careers, skills, seed, health (`test_careers_seed.py`)
- `GET /api/v1/careers` (3 careers, titles, counts, no `_id`, demonstration labels),
  `GET /api/v1/skills` (18 skills incl. all required pathways).
- `GET /api/v1/careers/full-stack-developer`: 8 required skills, 8 tasks,
  expectations map; unknown career → `404`.
- Seed document integrity: unique ids, prerequisites ⊂ skill set, weights > 0,
  tasks cover exactly the required skills, `recommended_resources == []`,
  **no `http(s)://` URLs anywhere in seed content**.
- Index specs: all expected unique indexes present, no `unique_name` kwarg;
  fake-enforced unique email raises `DuplicateKeyError`.
- `run_seed` idempotency on fake sync DB: run 1 upserts 18+3; run 2 upserts 0,
  matches 18+3; custom skill/career preserved; `_id`s and `created_at` stable;
  no user/profile docs created.
- Seed CLI (`main()`) with unreachable MongoDB → exit `1` with the documented error.
- `get_db` caching/close semantics; `ping_database` actually awaits
  `admin.command("ping")` (proven with a recording fake client);
  health endpoint reflects actual ping result (`healthy/connected` vs `degraded/disconnected`).
- Preserved behavior: root endpoint and AI Lab BFS/A*/Bayesian endpoints still `200`.

### Ownership (`test_ownership.py`)
- Skill gaps: uses only the caller's profile; body `user_id` ignored; `401`
  unauthenticated, `404` unknown career, `400` missing career.
- Recommendations: own-profile scoring; history bound to caller's `ObjectId`
  despite impersonation fields; `/generate` alias; ranking; private history;
  invalid preference → `400`.
- Roadmaps: generate (8 tasks, embedded hours `134`, `estimated_weeks`),
  current/by-id reads, task PATCH to `complete` (12.5%); Bob gets `404` for
  Alice's roadmap/task; Alice's progress unaffected by Bob's roadmap.
- Assessments/progress: created under caller's id despite client-supplied
  `student_id`; other user gets `404`/empty lists; owner fields stripped from responses.

### Real MongoDB integration (`test_real_mongodb_integration.py` — 4 skipped)
Opt-in via `RUN_MONGODB_INTEGRATION_TESTS=1` + `MONGODB_URI`. Each test first
does a real `admin.command("ping")` and skips if it fails. Covers:
1. Real index creation + unique email enforcement (`DuplicateKeyError`).
2. Real `run_seed` idempotency (18+3, custom record preserved, no demo users).
3. Full real flow: register → bcrypt stored → duplicate `409` → profile update
   persists → login ok/bad → `authenticate_user` → logout bumps
   `jwt_token_version` to 1 → new login carries `ver=1`.
4. Real serialization strips `password_hash`/`jwt_token_version`; JWT round-trip.

Skip reason recorded by pytest: *"Real MongoDB integration tests are opt-in:
set RUN_MONGODB_INTEGRATION_TESTS=1 and MONGODB_URI to a reachable server"*.

## 5. Live-app smoke test (no MongoDB)

Started `app.main:app` via `TestClient` (lifespan runs):

| Check | Result |
|-------|--------|
| Startup | degraded mode after ~3.1 s (server-selection timeout), warning logged |
| `GET /api/v1/health` | `200 {"status":"degraded","database":{"status":"disconnected","name":"careerpilot"}}` |
| `GET /api/v1/auth/me` (no token) | `401 ERR_UNAUTHORIZED` |
| `POST /api/v1/auth/register` | `503 ERR_DATABASE_UNAVAILABLE` — no raw driver error/host/traceback in body |
| `GET /api/v1/careers` | `503`, same safe envelope |
| `X-Request-ID` | present on responses |
| OpenAPI | all required Phase 2 routes present with single tags (`auth`, `profile`, `careers`, `skills`, …) and Bearer security on profile |

Seed CLI smoke test:

```
$ python -m app.database.seed
ERROR: Cannot seed because MongoDB is not reachable at the configured
MONGODB_URI (database 'careerpilot'). Reason: ServerSelectionTimeoutError...
EXIT=1
```

## 6. What is NOT verified (blocked on MongoDB)

- Real index build/enforcement, real seed execution, persistence across
  restarts, real `$inc` revocation, concurrent duplicate registration races.
- Frontend integration (frontend unchanged in Phase 2).

Run once MongoDB is available (see `PHASE_2_ASSESSMENT.md` §5):

```powershell
cd backend
$env:MONGODB_URI="mongodb://localhost:27017"; $env:JWT_SECRET="<strong secret>"
python -m app.database.seed
$env:RUN_MONGODB_INTEGRATION_TESTS="1"
python -m pytest tests -v
```

## 7. Warnings

11 warnings, all upstream deprecations (`starlette.testclient` → `httpx2`,
`HTTP_422_UNPROCESSABLE_ENTITY` constant). No test failures or runtime warnings
from application code (one earlier "coroutine never awaited" test bug was fixed).
