# Phase 4 Implementation Summary

Companion to `PHASE_4_ASSESSMENT.md` (audit + plan, written before coding).
Real MongoDB was provided mid-phase and verified — see
`REAL_MONGODB_VERIFICATION.md`. Final counts: **97 passed** (91 mocked/unit
+ 6 real Atlas), 0 skipped when `RUN_MONGODB_INTEGRATION_TESTS=1`.

## Implemented

1. **Real MongoDB verification** — Atlas ping/seed/indexes/health/careers
   verified live; app DB seeded (18 skills, 3 careers). Test config moved to
   `MONGODB_TEST_URI` / `MONGODB_TEST_DATABASE_NAME` (isolated, dropped per
   test; refuses to run against the app DB name). Restart-persistence test added.
2. **Auth hardening** — 15-min access tokens (env), opaque refresh tokens
   (SHA-256 at rest, `refresh_tokens` collection), rotation + reuse detection
   (revoke-all), logout revokes refresh tokens, `POST /auth/refresh`.
   In-memory rate limiting (auth/refresh/assessment/AI, env-configured, 429 envelope).
3. **Assessment engine v2** — per-question `topic`; configurable length with
   difficulty-balanced selection; optional seeded shuffle; stateless adaptive
   endpoint (correct→up/same, wrong→down, no repeats); responses distinguish
   `observed_score` / `estimated_mastery` / `confirmed_proficiency`.
4. **Scheduling** — `scheduling_service` weekly allocator over planner tasks
   (capacity, strict dependency weeks, oversized-task weeks, cycles,
   completed/mastered skipping); stored on generate + `POST /roadmaps/{id}/schedule`.
5. **Analytics** — five owner-scoped endpoints (dashboard/skills/learning/
   assessments/roadmap) computed from real records with insufficient-data flags.
6. **Evidence aliases** — explicit `SKILL_ALIASES` map in scoring with
   traceable match details (`evidence_entry`, `normalized_skill`,
   `matching_rule`, `exactness`); no fuzzy matching.
7. **Data model decision** — embedded roadmap tasks canonical;
   `roadmap_tasks` index specs removed (`ROADMAP_DATA_MODEL.md`).

## Preserved

All Phase 2/3 formulas, routes, response keys, seed data, manual assessment
POST, and the 53+23 pre-existing tests (76) pass unchanged; the only
signature change is internal (route handlers gained a `Request` parameter
for rate limiting, transparent to clients).

## New environment variables

`MONGODB_TEST_URI`, `MONGODB_TEST_DATABASE_NAME`, `REFRESH_TOKEN_EXPIRE_DAYS`,
`RATE_LIMIT_AUTH_PER_MINUTE`, `RATE_LIMIT_REFRESH_PER_MINUTE`,
`RATE_LIMIT_ASSESSMENT_PER_MINUTE`, `RATE_LIMIT_AI_PER_MINUTE`;
`ACCESS_TOKEN_EXPIRE_MINUTES` default changed 1440 → 15. See `backend/.env.example`.
