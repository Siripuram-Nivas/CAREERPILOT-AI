# Phase 4 Test Report

Date: 2026-12-26. MongoDB Atlas reachable and used for real tests
(credentials only in local `backend/.env`, never printed).

## Results

```
97 tests collected
97 passed, 0 skipped   (with RUN_MONGODB_INTEGRATION_TESTS=1 against Atlas)
91 mocked/unit + 6 real-MongoDB
```

Without the opt-in flag the same suite reports `91 passed, 6 skipped`.

## Breakdown

| Suite | Count | DB |
|-------|-------|----|
| Phase 1/2 regression (`test_auth, test_profile, test_careers_seed, test_ownership, test_security`) | 53 | fake/none |
| Phase 3 (`test_phase3_scoring, test_phase3_api`) | 23 | fake/none |
| Phase 4 auth (`test_phase4_auth`) | 5 | fake |
| Phase 4 assessments (`test_phase4_assessments`) | 4 | fake/none |
| Phase 4 scheduling/analytics/evidence (`test_phase4_scheduling_analytics`) | 6 | fake/none |
| Real MongoDB (`test_real_mongodb_integration`) | 6 | **Atlas (isolated test DBs)** |

## Phase 4 highlights

- Auth: access lifetime ≈15 min asserted from claims; refresh stored only as
  SHA-256; rotation marks old token `rotated`; reuse → all revoked + 401;
  expired/invalid refresh → 401; logout revokes refresh + access version;
  login rate limit → 429 `ERR_RATE_LIMITED` with `Retry-After`.
- Assessments: balanced difficulty selection, topics present, seeded shuffle
  deterministic, adaptive start-at-intermediate / correct-up / wrong-down /
  completion, answer secrecy on questions+adaptive+submit+history,
  observed/estimated/confirmed distinction, opt-in never-downgradepreserved.
- Scheduling: dependency strictly-earlier-week, capacity fill, oversized
  task alone+flagged, cycles unscheduled, completed skipping, API generate
  schedule coverage + reschedule (graph unchanged) + 422 on zero hours + 404 cross-user.
- Analytics: empty-user zeros with `insufficient_data`, populated dashboard/
  skills/learning/assessments/roadmap values from real records, −100-point
  improvement computed from two attempts, cross-user isolation.
- Evidence: `JS/ReactJS/Mongo/Node` aliases matched with traceable details;
  `Java`/`Golang` correctly unmatched; case-insensitive exact match intact.
- Real MongoDB (executed): ping, index creation, unique enforcement, seed
  idempotency, register→profile→login→logout persistence, Phase 3 flow
  (recommendations/gaps/roadmap/quiz/progress), client-restart persistence.
  Two initial failures were test-expectation bugs found by the real run
  (mastered-task set; direct-call signature) — fixed in tests.

## Live verification (separate from pytest)

- `python -m app.database.seed` → 18 skills + 3 careers upserted, 27 indexes.
- App lifespan health: `healthy / connected`; `GET /careers` → 3 careers.

## Known test limitations

- Fake DB still implements only the used Mongo subset; real-DB execution is
  what validates driver behavior (now covered for the exercised paths).
- Rate limiter is per-process memory (documented); tests reset it per client.
