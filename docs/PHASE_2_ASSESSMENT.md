# CareerPilot AI — Phase 2 Assessment

Date: 2026-12-26
Scope: authentication, student profiles, career/skill seed data, ownership,
error handling/logging, automated tests and documentation for the existing
FastAPI backend. The nine existing AI modules and the frontend were not
replaced.

## 1. Pre-Implementation Findings

Each relevant file was inspected before changes were made.

| Area | File | Finding before Phase 2 |
|------|------|------------------------|
| App assembly | `app/main.py` | Lifespan called `init_db()` but the health endpoint did **not** `await` the Motor ping (`client.admin.command("ping")` returned a coroutine, so it could falsely report `"connected"`). No error handlers, no request logging, no profile/skills routers. |
| Config | `app/core/config.py` | Hardcoded default `JWT_SECRET`; CORS parsed ad hoc. |
| Security | `app/core/security.py` | Placeholders only: `authenticate_user()` returned `None`, `create_access_token()` returned `placeholder-jwt-token-...`, `decode_access_token()` returned `None`. No password hashing. |
| Auth dependency | — | Did not exist. |
| Auth routes | `app/api/v1/auth.py` | Placeholder register/login returning static data; no logout/me; hardcoded test credentials. |
| Profile routes | `app/api/v1/users.py` | Hardcoded `Depends(lambda: {"id": "test-user-123"})` identity, missing `os` import, returned template data, never wrote MongoDB. No canonical `/api/v1/profile`. |
| DB indexes | `app/database/schemas.py` | Invalid PyMongo keyword `unique_name=` passed to `create_index`; `create_indexes` never awaited with Motor; no single source for index creation in lifespan. |
| DB connection | `app/database/connection.py` | Client/database handling lacked fast failure timeouts and a real awaited ping helper; `close_mongodb_client` left stale globals. |
| Compatibility import | `app/core/database.py` | `get_database()` accessors returned `None`; `ai_coach.py`/`ai_lab.py` still imported from it. |
| Careers / skills | `app/api/v1/careers.py` | Only partial list/detail; missing `/api/v1/skills`; leaked `_id`; router prefix duplication. |
| Skill gaps | `app/api/v1/skill_gaps.py` | **Cross-user data leak:** loaded `student_profiles.find_one({})` (first arbitrary profile) and no auth. Double-prefixed router (`/api/v1/skill-gaps/api/v1/skill-gaps`). |
| Recommendations | `app/api/v1/recommendations.py` | Unauthenticated; trusted client-supplied `profile_data`; no persistence/history. |
| Roadmaps | `app/api/v1/roadmaps.py` | Broken: undefined `current_user`, `uuid`, `datetime`, `identify_skill_gaps`, `carrier_doc`; task update used an invalid array path; no ownership. |
| Assessments | `app/api/v1/assessments.py` | Placeholder stubs returning static data; no auth, no persistence. |
| Progress | `app/api/v1/progress.py` | Placeholder stubs returning static data; no auth, no persistence. |
| AI Coach / AI Lab | `app/api/v1/ai_coach.py`, `ai_lab.py` | Imported removed `get_database`; AI modules themselves preserved. |
| Seed data | — | Did not exist. |
| Tests / docs | — | No tests, no `.env.example`, no `requirements.txt`, no README. |

## 2. MongoDB Verification

A real ping was executed before any database-dependent work:

```python
MongoClient("mongodb://localhost:27017", serverSelectionTimeoutMS=2000).admin.command("ping")
```

Result: `pymongo.errors.ServerSelectionTimeoutError` — no MongoDB server
answered. Additional checks:

- Environment variables `MONGODB_URI`, `DATABASE_NAME`, `JWT_SECRET` were not
  set; `backend/.env` did not exist.
- `mongod` was not on `PATH`; no MongoDB Windows service or installation
  directory was found; `mongosh` exists but has no server to reach; Docker is
  not installed.
- No Atlas connection string was provided.

**Conclusion:** a real MongoDB server is unavailable in this environment.
Per the Phase 2 rules:

- All implementation is real MongoDB-targeting code (Motor/PyMongo, indexes,
  unique constraints, `$inc`, upserts). No in-memory database is used as a
  stand-in inside the application.
- Automated tests that do not need a server run against an isolated in-memory
  fake (`tests/fake_mongo.py`) and are clearly labeled **unit/mocked tests**.
- Real MongoDB integration tests are written in
  `tests/test_real_mongodb_integration.py` and are skipped unless
  `RUN_MONGODB_INTEGRATION_TESTS=1` with a reachable `MONGODB_URI`; they first
  perform a real ping and skip if it fails.
- Real-index enforcement, real upsert behavior, persistence across restarts and
  live seed execution are **blocked/unverified** here and must be run in an
  environment with MongoDB. See `docs/PHASE_2_TEST_REPORT.md`.

Required configuration for a full run (documented in `backend/.env.example`):

```env
MONGODB_URI=mongodb://localhost:27017
DATABASE_NAME=careerpilot
MONGODB_SERVER_SELECTION_TIMEOUT_MS=3000
JWT_SECRET=<generate with: python -c "import secrets; print(secrets.token_urlsafe(48))">
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=1440
CORS_ORIGINS=http://localhost:5173,http://localhost:3000
```

## 3. What Was Implemented

| Requirement | Status | Where |
|-------------|--------|-------|
| Config without hardcoded JWT secret | Done | `app/core/config.py`, `app/core/security.py` (ephemeral secret + warning if unset) |
| bcrypt hashing, no plaintext/hash leakage | Done | `app/core/security.py` (bcrypt 5.1.0, cost 12, 72-byte handling, dummy-hash timing equalization) |
| `POST /api/v1/auth/register` | Done | `app/api/v1/auth.py`, `app/schemas/auth.py` (normalization, validation, 409 duplicates, profile creation + rollback) |
| `POST /api/v1/auth/login` | Done | `app/api/v1/auth.py` (generic 401 for unknown/wrong/inactive) |
| Reusable current-user dependency | Done | `app/core/dependencies.py` (`get_current_user`, 401/403 cases, token version check) |
| `POST /api/v1/auth/logout` | Done (real revocation) | Increments `users.jwt_token_version`; all outstanding tokens for the user become invalid; honestly documented |
| `GET /api/v1/auth/me` | Done | User + own profile |
| `GET/PUT/PATCH /api/v1/profile` | Done | `app/api/v1/profile.py`, `app/services/profile_service.py`, `app/schemas/profile.py` |
| `GET /api/v1/profile/completion` | Done | 12 required fields |
| Legacy `/api/v1/users/*` aliases | Done, authenticated | `app/api/v1/users.py` (shared service) |
| Seed data for 3 careers + skills | Done (code not executed vs real DB) | `app/database/seed_data.py` (18 skills, 3 careers, levels, weights, prerequisites, tasks), `app/database/seed.py` (idempotent upserts, labels, no URLs, no student seeds) |
| Ownership throughout app | Done | Profile, skill gaps, recommendations/history, roadmaps, assessments, progress all filter by JWT user `_id`; client identity ignored/rejected |
| Structured logging, safe errors | Done | Request-ID middleware, `PyMongoError` → 503, generic 500, unified envelopes in `app/main.py`; no secrets/bodies logged |
| Swagger documentation | Done | Auth, profile, careers (list + detail), skills tags/routes visible in `/openapi.json` & `/docs` |
| Automated tests | Done (53 isolated pass; 4 real-DB skipped) | `backend/tests/` |
| Docs | Done | `AUTHENTICATION_DESIGN.md`, `STUDENT_PROFILE_DESIGN.md`, `DATABASE_SCHEMA.md`, `PHASE_2_TEST_REPORT.md`, this file, root `README.md`, `backend/.env.example`, `backend/requirements.txt` |
| DB index definitions | Fixed | `app/database/schemas.py` (`unique=True, name=...`, 25 indexes, async/sync apply, safe serializer) |
| Health endpoint | Fixed | `app/main.py` + `app/database/connection.py` real awaited ping, degraded mode |

## 4. Verification Performed

- `python -m pytest tests -q`: **53 passed, 4 skipped** (real MongoDB tests).
- App started via `TestClient` with lifespan against the real (unreachable)
  MongoDB:
  - startup completed in ~3.1 s (server selection timeout), logged degraded
    mode;
  - `GET /api/v1/health` → `200 {"status": "degraded", "database": {"status": "disconnected", "name": "careerpilot"}}`;
  - `GET /api/v1/auth/me` without token → `401` envelope;
  - `POST /api/v1/auth/register` and `GET /api/v1/careers` → `503
    ERR_DATABASE_UNAVAILABLE`, response contains no raw driver error,
    traceback, host or collection details;
  - `X-Request-ID` echoed on responses.
- OpenAPI schema contains all required routes with tags/security:
  `/api/v1/auth/{register,login,logout,me}`, `/api/v1/profile` (GET/PUT/PATCH),
  `/api/v1/profile/completion`, `/api/v1/careers`,
  `/api/v1/careers/{career_id}`, `/api/v1/skills`, plus recommendations,
  skill-gaps, roadmaps, assessments, progress and preserved AI Lab/AI Coach
  routes.

## 5. Blocked / Not Verified in This Environment

These items require a running MongoDB (local or Atlas) and must be verified
when one is available:

1. Execution of `python -m app.database.seed` against a real database
   (expected: 18 skills + 3 careers upserted on first run, 0 upserted / 18+3
   matched on second run, custom records preserved).
2. Real unique-index enforcement for `users.email`,
   `student_profiles.user_id`, `careers.career_id`, `skills.skill_id`,
   `recommendation_history.analysis_id`.
3. Real persistence across application restarts (registered user/login/profile).
4. Real `$inc` token-version logout behavior against MongoDB.
5. The four tests in `tests/test_real_mongodb_integration.py` (skipped here).

Command to run them once MongoDB is reachable:

```powershell
cd backend
$env:MONGODB_URI = "mongodb://localhost:27017"   # or an Atlas URI
$env:DATABASE_NAME = "careerpilot"
$env:JWT_SECRET = "<strong random secret>"
python -m app.database.seed
$env:RUN_MONGODB_INTEGRATION_TESTS = "1"
python -m pytest tests/test_real_mongodb_integration.py -v
python -m pytest tests -q
```

## 6. Known Limitations / Follow-ups

- **No refresh tokens / per-token denylist.** Logout increments
  `jwt_token_version`, which revokes *all* tokens for the user. Documented in
  `AUTHENTICATION_DESIGN.md`; the endpoint does not claim tokens are stateless.
- **No rate limiting / lockout** on login in Phase 2 (noted in API spec as a
  general requirement).
- **`roadmap_tasks` and `ai_execution_logs`** are indexed but not written yet;
  roadmap tasks are embedded in `roadmaps.tasks`.
- **No MongoDB `$jsonSchema` validators**; validation is application-level
  plus indexes.
- **`ai_coach` endpoints** (`/api/v1/ai-coach/analyze`, `/skill-gaps`) remain
  stateless transforms of the supplied profile (preserving the existing AI
  module contract); they do not read or persist other users' private data.
  No chat history persistence exists in the codebase.
- **Test fake limitations:** `tests/fake_mongo.py` implements only the subset
  of MongoDB operations used by the app (single-field filters, `$set`, `$inc`,
  `$setOnInsert`, basic unique checks, dotted path set, bulk upserts). It does
  not emulate transactions, full query operators, collation or real index
  types; passing unit tests do not substitute for the real integration suite.
- **Deprecation warnings:** Starlette `TestClient`/httpx and
  `HTTP_422_UNPROCESSABLE_ENTITY` deprecation warnings appear in test output;
  they are upstream warnings and do not affect behavior.

## 7. Final Status

Phase 2 is implemented and verified to the extent possible without a MongoDB
server. All 53 isolated tests pass; the four real MongoDB integration tests
are present, opt-in, and explicitly reported as blocked in this environment
rather than silently faked. Remaining work is limited to running the seed and
integration tests against a real MongoDB instance and the follow-ups listed in
Section 6.
