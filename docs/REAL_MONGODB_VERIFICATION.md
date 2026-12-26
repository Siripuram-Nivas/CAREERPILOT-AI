# Real MongoDB Verification (Phase 4)

## Result: VERIFIED against MongoDB Atlas

On 2026-12-26 the project owner provided a MongoDB Atlas connection string.
It was stored locally in `backend/.env` (git-ignored; never written to docs,
logs, or test output) and used only through environment variables.

| Check | Result |
|-------|--------|
| `admin.command("ping")` | **OK** (`ok: 1`) |
| Selected app database `careerpilot` | reachable; initially empty (no collections) |
| Seed (`python -m app.database.seed`) | 18 skills + 3 careers upserted; 27 indexes ensured |
| Collections after seed | `users, student_profiles, careers, skills, assessments, roadmaps, progress, recommendation_history, refresh_tokens, ai_execution_logs` (10; `roadmap_tasks` intentionally absent — see ROADMAP_DATA_MODEL.md) |
| Unique indexes | `idx_users_email_unique` unique ✓; `idx_refresh_tokens_hash_unique` unique ✓ |
| Health endpoint (`GET /api/v1/health` via app lifespan) | `200 {"status":"healthy","database":{"status":"connected"}}` |
| `GET /api/v1/careers` | 200, 3 seeded careers |
| Real integration tests | **6 passed** (see below) |

## Test configuration (Phase 4)

Real tests use dedicated variables, never the application database:

```env
MONGODB_TEST_URI=<local or Atlas URI>
MONGODB_TEST_DATABASE_NAME=careerpilot_test
RUN_MONGODB_INTEGRATION_TESTS=1
```

Each test derives an isolated `careerpilot_test_<random>` database, drops it
afterwards, and skips with a clear reason if the ping fails or if the test DB
name equals `DATABASE_NAME`. The Atlas string used for verification is **not**
recorded here.

## What the 6 real tests prove (executed, passed)

1. Index creation + unique email enforcement (`DuplicateKeyError`).
2. Seed idempotency on a real DB (18+3 upserts, custom record preserved,
   no demo users/profiles created).
3. Full auth/profile flow on real MongoDB: register (bcrypt stored),
   duplicate → 409, profile update persists, login ok/wrong-password,
   logout bumps `jwt_token_version` to 1, relogin carries new version.
4. Serialization strips `password_hash`/`jwt_token_version`; JWT round-trip.
5. Phase 3 flow: recommendations persisted, gaps with real task ids,
   personalized roadmap (mastered skipping), quiz submit with opt-in
   proficiency update persisted, roadmap task update writes progress.
6. Persistence across client restart: insert → close client → reopen →
   read/update/delete verified.

## Mocked vs real

The other 91 tests use the in-memory fake (`tests/fake_mongo.py`) via
dependency override and never touch the network. Full-suite run with
`RUN_MONGODB_INTEGRATION_TESTS=1`: **97 passed** (91 mocked/unit + 6 real).

## Reproduce

```powershell
cd backend
Copy-Item .env.example .env   # set MONGODB_URI, MONGODB_TEST_URI, JWT_SECRET, ...
python -m app.database.seed
$env:RUN_MONGODB_INTEGRATION_TESTS="1"
python -m pytest tests -q
```

Without a reachable server the app starts degraded, health reports
`disconnected`, DB endpoints return safe `503`s, and the 6 real tests skip.
