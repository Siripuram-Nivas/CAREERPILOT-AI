# CareerPilot AI — Phase 3 Test Report

Date: 2026-12-26. Environment: Windows, Python 3.15, **no reachable MongoDB**
(real ping → `ServerSelectionTimeoutError`, re-verified this phase).

## Headline result

```
81 tests collected
76 passed   (53 Phase 1/2 regression + 23 new Phase 3)
5 skipped   (real-MongoDB integration, opt-in)
```

Command: `cd backend && python -m pytest tests -q`

## New tests (23)

### `tests/test_phase3_scoring.py` (13) — pure logic
- Relative ratio scoring (beginner-vs-beginner = 100% of weight; intermediate
  vs advanced ≈ 66.67); unknown vs absent distinguished; empty profile →
  all-zero scores with deterministic career_id tie-break.
- Ranking reflects real skills (analyst profile → Data Analyst first at
  skill_score 58.7; frontend profile → Full Stack first).
- Preference component + renormalization (17.65 worked example), evidence
  component from projects (16.67 → composite 2.94), configurable weights,
  invalid weights rejected.
- Gap priorities: downstream multiplier, prerequisite status, met/intact
  rows, priority ordering (javascript 8.1 > nodejs 8.0).
- Roadmap: topological order + parallel phases (fs-01/fs-06 phase 1),
  milestone criteria, capstone classification; adaptation (mastered tasks
  skipped, satisfied prerequisites dropped, React immediately startable);
  cycle detection (`sequence_valid=false`); fallback task synthesis for
  careers without `learning_tasks`.
- Progress summary: count vs hours-weighted completion, blocked next-task
  exclusion, resume ordering.

### `tests/test_phase3_api.py` (10) — FastAPI + FakeDatabase
- Recommendations: breakdown weights sum to 1, custom skill-only weights,
  negative weights → 422; scores change after profile skill update; empty
  profile → 200 with zeros; history carries compatibility fields.
- Compatibility endpoint: 200 with breakdown, 401 unauthenticated, 404 unknown.
- Skill gaps: real `learning_task_id`/title, weights, priority order, weighted gap.
- Roadmaps: mastered skipping via API, phases/milestones present, duplicate
  generation creates a distinct roadmap and becomes current.
- Progress: PATCH task → progress record + 12.5% roadmap completion + next
  tasks; POST progress syncs roadmap; invalid status → 422; cross-user 404/empty.
- Assessments: questions hide `correct_index`/`explanation` (asserted on raw
  response text); perfect submit → 3/3 pass, suggested `intermediate`,
  profile unchanged by default; opt-in update raises proficiency; failing
  attempt never downgrades; duplicate/missing/unknown/out-of-range answers
  → 422, unknown skill → 404, unauthenticated → 401/404-safe; history private
  and answer-key-free.
- AI Coach agent + legacy engine: real scores (not all 75), correct top career.

## Regression

All 53 Phase 2 tests pass unchanged (auth, profile, careers/seed, ownership,
security), including contracts Phase 3 intentionally preserved:
`match_score`, roadmap headline `completion_percentage` (count-based),
`tasks[0]`, total hours 134 for an empty profile, manual assessment POST.

Two initial Phase 3 test failures were test-authoring bugs (missing seed load;
wrong expected met-count) — fixed in the tests, not by weakening assertions
on product behavior.

## Real MongoDB integration (skipped, not verified)

`tests/test_real_mongodb_integration.py` — 5 tests, all skipped here:
4 from Phase 2 + `test_real_phase3_intelligence_flow` (seed → register →
profile → recommendations persisted → gaps → personalized roadmap → quiz
with opt-in profile update → roadmap task progress), each using an isolated
`careerpilot_test_*` database dropped afterwards, gated on
`RUN_MONGODB_INTEGRATION_TESTS=1` and a real ping.

## OpenAPI smoke check

All Phase 3 routes present with single tags:
`recommendations{'' ,/generate,/history,/{career_id}/compatibility}`,
`skill-gaps{/analyze,/}`, `roadmaps{/generate,/current,/tasks/{id},/{id}}`,
`assessments{'',/history,/questions,/submit,/{id}}`,
`progress{'',/{id}}` — 40 paths total, no duplicates.

## Not verified

- Real MongoDB index builds, seed run, persistence across restarts (blocked, above).
- Frontend consumption of new fields (frontend untouched in Phase 3).

To verify with a real server:

```powershell
cd backend
$env:MONGODB_URI="mongodb://localhost:27017"; $env:JWT_SECRET="<strong secret>"
python -m app.database.seed
$env:RUN_MONGODB_INTEGRATION_TESTS="1"
python -m pytest tests -q
```
