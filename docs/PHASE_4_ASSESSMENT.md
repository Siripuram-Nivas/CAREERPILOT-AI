# CareerPilot AI — Phase 4 Assessment (pre-implementation audit)

Date: 2026-12-26. Method: inspected `app/main.py`, `app/core/*`,
`app/database/{connection,schemas}.py`, `app/api/v1/*`, `app/services/*`,
`app/ai_engine/**` (incl. assessments), `tests/`, `docs/`; ran the suite.

## 0. Update during Phase 4: MongoDB VERIFIED

Mid-implementation the owner provided an Atlas connection string (stored only
in local `backend/.env`). Real ping, seed, indexes, health and all 6 real
integration tests **passed against Atlas**; the app database was seeded.
See `REAL_MONGODB_VERIFICATION.md`. The blockers below describe the
pre-implementation audit state; the final suite is **97 passed** (91 mocked +
6 real). Auth default access lifetime is now 15 min with rotating refresh
tokens; see `AUTHENTICATION_SECURITY.md`.

## 1. Baseline verification (pre-implementation)

- Test suite before changes: **76 passed, 5 skipped** (53 Phase 1/2 + 23 Phase 3).
- Real MongoDB ping (`admin.command("ping")`, 1.5–2 s timeout):
  **`ServerSelectionTimeoutError`**. `MONGODB_URI`, `MONGODB_TEST_URI`,
  `JWT_SECRET` are all unset; no local server, Docker, or Atlas URI exists in
  this environment. → Real-DB verification remains **blocked**; Phase 4 adds
  `MONGODB_TEST_URI` / `MONGODB_TEST_DATABASE_NAME` test configuration and one
  persistence-across-restart test, all opt-in/skipped here.

## 2. Current functionality (confirmed by inspection + tests)

- Auth: bcrypt-12, normalized unique email, 1:1 profile with rollback,
  generic login errors, JWT access tokens (`sub/email/ver/type/jti/iat/exp`),
  `get_current_user` (401 invalid/expired/revoked, 403 inactive), logout =
  `jwt_token_version` bump revoking all access tokens. **Access-token default
  lifetime is 1440 min (24 h) — long-lived. No refresh tokens. No rate limiting.**
- Scoring (`structured-engine-v2`): requirement-relative skill score;
  composite compatibility skill .70 / preference .15 / evidence .15
  (renormalized, configurable); gap priority
  `weight×(0.25+0.75×gap_ratio)×(1+0.10×downstream)`.
  **Evidence matching is exact-token only** (`JS` ≠ `javascript`).
- Roadmaps: Kahn topo-sort, parallel phases, mastery skipping; tasks embedded
  in `roadmaps` docs; **`roadmap_tasks` collection/indexes exist but are never
  written** (dual-model ambiguity to resolve in Phase 4).
- Progress: synced with roadmap tasks both ways; resume/next views.
- Assessments: 54 MCQs (3/skill: 2 beginner + 1 intermediate), questions have
  no `topic`; fixed-length (all 3), fixed order; server scoring, pass ≥60%,
  suggested proficiency (never `advanced`), opt-in never-downgrade update;
  answers stripped by serializers. **No selection/length/adaptive options.**
- Analytics: **no `/analytics` endpoints exist** (only summary counts inside
  progress responses). No scheduling layer (only `estimated_weeks` per task).
- DB: 28 indexes; health = real awaited ping; degraded mode + safe 503s.
- Tests: unit (pure logic), mocked-DB API tests (fake in `tests/fake_mongo.py`),
  5 opt-in real-MongoDB tests (fixture used only `MONGODB_URI`).

## 3. Technical limitations & security gaps → Phase 4 plan

| # | Gap | Planned fix (this phase) |
|---|-----|--------------------------|
| 1 | 24 h access tokens, no refresh/rotation | 15-min access default (`ACCESS_TOKEN_EXPIRE_MINUTES`, env-overridable) + opaque refresh tokens, SHA-256 hash-at-rest in `refresh_tokens`, rotation with reuse detection (revoke-all on reuse), logout revokes refresh tokens too |
| 2 | No rate limiting (spec §16 unimplemented) | In-memory fixed-window limiter (single-instance documented), env-configured limits, consistent 429 envelope; keys scoped by IP+email (auth) or user id (assessment/AI) so legitimate test flows are unaffected |
| 3 | Fixed 3-question, fixed-order quizzes; no topics | `topic` per question (index-aligned topic map), configurable `count`, difficulty-balanced selection, optional seeded shuffle, simple explainable adaptive endpoint; observed/suggested/estimated/confirmed clearly separated |
| 4 | No weekly scheduling (only per-task weeks) | `services/scheduling_service.py`: dependency-aware weekly allocation respecting capacity + completed/mastered, excessive-task and cycle handling, `POST /roadmaps/{id}/schedule` rescheduling without altering the task graph |
| 5 | No analytics APIs | `services/analytics_service.py` + 5 `GET /api/v1/analytics/*` endpoints computed from caller records only; insufficient-data flags instead of fabricated trends |
| 6 | Exact-token evidence | Explicit documented alias map (`js→javascript`, `reactjs→react`, `nodejs→nodejs`, `mongo→mongodb`, …) with variants and traceable match details (`evidence_entry`, `normalized_skill`, `rule`, `exactness`) |
| 7 | `roadmap_tasks` ambiguity | Decision: embedded tasks are canonical (see `ROADMAP_DATA_MODEL.md`); remove its index specs, document the retained empty collection as deprecated/unused |
| 8 | Test DB config | `MONGODB_TEST_URI`/`MONGODB_TEST_DATABASE_NAME` (never the app DB), restart-persistence test added |

## 4. Non-goals / preserved behavior

Scoring formulas unchanged (no defect demonstrated); education fields remain
unscored; manual assessment POST, Phase 2/3 response keys, seed data, and all
existing routes preserved; no new packages; no frontend work.

## 5. Blockers

Real MongoDB verification only (see §1). Everything else is implemented and
mock-tested; real-DB tests stay opt-in and are reported as **skipped**, with
run instructions in `docs/REAL_MONGODB_VERIFICATION.md`.
