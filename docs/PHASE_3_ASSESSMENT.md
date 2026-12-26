# CareerPilot AI — Phase 3 Assessment

Date: 2026-12-26. Scope: career intelligence — recommendation engine,
skill-gap analysis, personalized roadmaps, progress tracking, assessment
engine. Phase 1/2 functionality preserved (53 regression tests pass unchanged).

## 1. Audit findings (Step 1–2)

| Area | Before Phase 3 | Action |
|------|----------------|--------|
| `ai_engine/recommendations/scoring.py` | Absolute proficiency values (`beginner=0.5…`) — meeting a *beginner* requirement scored 50%; gaps had no weight/prerequisites/priority score; recommended task was a fabricated string | Qualifying rewrite: requirement-relative ratios, composite compatibility, enriched gaps (Phase 2 return keys preserved) |
| `ai_engine/recommendations/engine.py` | Broken: undefined `profile`, sync `find_one` on async DB, missing import | Fixed to delegate to scoring over seed career data |
| `ai_engine/agent.py` (AI Coach) | Hardcoded `match_score = 75` for every career | Real `calculate_career_compatibility` over seed careers |
| `api/v1/recommendations.py` | JWT-scoped, but single absolute skill score only; no breakdown, no per-career endpoint | Composite compatibility + breakdown + weights config + `GET /{career_id}/compatibility`; history stores v2 fields |
| `api/v1/skill_gaps.py` | Thin formatting; prerequisites always `[]`; fabricated task text | Enriched gaps (weights, gap levels, severity, priority_score, prerequisite status, real `learning_task_id`/title) |
| `api/v1/roadmaps.py` | Ignored student proficiency (same tasks for everyone); no phases/milestones/objectives; progress unrelated | `services/roadmap_service`: mastery skipping, topo sequencing, parallel phases, milestones, criteria; task PATCH writes progress |
| `api/v1/progress.py` | Standalone records; client-chosen free-text status; no roadmap link | Validated statuses, roadmap sync both ways, resume/next/milestone summary, skill proficiency snapshot |
| `api/v1/assessments.py` | Accepted client-reported scores only; no questions, no server scoring | MCQ bank + server-scored submit, answer secrecy, opt-in proficiency update, career-linked recommendations. Manual-record POST preserved |
| `database/schemas.py` | 25 indexes | +3 indexes (roadmaps.student_id, progress.roadmap_id, assessments student+taken) = 28 |
| Seed data | 18 skills / 3 careers with prerequisites + learning tasks | Kept as-is; Phase 3 consumes it (no fabricated requirements added) |

MongoDB re-verified unavailable: real ping → `ServerSelectionTimeoutError`.
All Phase 3 behavior is therefore tested with mocked DB + pure-logic unit
tests; one opt-in real-MongoDB test was added and is skipped here.

## 2. What was implemented (Step 3–8)

**Recommendation engine** — see `CAREER_RECOMMENDATION_DESIGN.md`.
Requirement-relative skill score; composite compatibility (skill 0.70 /
preference 0.15 / evidence 0.15, renormalized over available components,
configurable per request); ranked output with `score_breakdown`, top priority
gaps, structured explanation factors; history persisted per run.

**Skill gaps** — see `SKILL_GAP_ANALYSIS_DESIGN.md`. gap_levels/severity,
`priority_score = weight × (0.25 + 0.75×gap_ratio) × (1 + 0.10×downstream)`,
prerequisite status, real learning tasks.

**Roadmaps** — see `ROADMAP_GENERATION_DESIGN.md`. Proficiency-adaptive
(mastered tasks skipped), Kahn topological sequencing, parallel phases,
milestones with criteria, objectives/assignments/project classification,
cycle detection, weighted + count completion, resume views.

**Progress** — validated statuses; roadmap⇄progress synchronization;
`GET /progress` summary with roadmap completion, next/resume tasks,
milestones, and current skill proficiency. Ownership exclusive to caller.

**Assessments** — see `ASSESSMENT_ENGINE_DESIGN.md`. 54-question bank
(3×18 skills), answers never serialized, complete-submission scoring,
pass ≥60%, conservative suggested proficiency, opt-in never-downgrade profile
update, career-linked recommendations.

Business logic lives in `scoring.py`, `services/roadmap_service.py`, and
`services/assessment_service.py`; routes stay thin. No new packages.

## 3. API changes (all additive; existing contracts preserved)

| Endpoint | Change |
|----------|--------|
| `POST /api/v1/recommendations` (+`/generate`) | Response adds `compatibility_score`, `skill_score`, `score_breakdown`, `weights`, `met_skills`, `partial_skills`, `top_priority_gaps`, `explanation_factors`; optional `weights` in request. `match_score` now = compatibility (skill-only requests unchanged in meaning) |
| `GET /api/v1/recommendations/history` | Adds compatibility/breakdown fields when present |
| `GET /api/v1/recommendations/{career_id}/compatibility` | **New** |
| `POST /api/v1/skill-gaps/analyze` | Gaps enriched; `priority_gaps`, `weighted_gap` added |
| `POST /api/v1/roadmaps/generate` | Personalized tasks; adds `phases`, `milestones`, `already_mastered_tasks`, `career_id`, weighted completion, next/resume ids |
| `GET /api/v1/roadmaps/current`, `GET /{id}` | Same additions |
| `PATCH /api/v1/roadmaps/tasks/{id}` | Adds weighted %, next ids, `progress_id` |
| `POST /api/v1/progress` | `completion_status` now enum-validated; response adds `roadmap_sync`; syncs roadmap task |
| `GET /api/v1/progress` | Summary extended (roadmap %, next/resume, milestones, proficiency); `roadmap_progress` top-level added |
| `GET /api/v1/assessments/questions?skill_id=` | **New** (answer-free) |
| `POST /api/v1/assessments/submit` | **New** (server-scored) |
| `POST /api/v1/assessments` | Unchanged manual record |

## 4. Database changes

No new collections. New fields: `recommendation_history.{weights,
recommendations[].compatibility_score/skill_score/score_breakdown/
top_priority_gaps}`, `roadmaps.{phases, milestones, already_mastered_tasks,
sequence_valid, warnings, tasks[].phase_number/task_kind/objectives/
criteria/…}`, `progress.{source, skill_id}`, `assessments.{percentage,
passed, suggested_proficiency, answers[]}` (quiz attempts). Three indexes
added (see audit table). No existing collections/fields removed; seed script
unchanged and still idempotent; custom records untouched.

## 5. Verification status

- Implemented + unit/API-tested (mocked DB): **76 passed, 5 skipped**.
  Phase 1/2 regression: the original 53 tests all still pass.
- Real MongoDB: **not verified** (no server). 5 opt-in integration tests
  (4 Phase 2 + 1 Phase 3 flow) are skipped, never faked.
- Details: `PHASE_3_TEST_REPORT.md`.

## 6. Known limitations → Phase 4 candidates

1. Run seed + 5 real-MongoDB integration tests; verify index builds.
2. Larger, difficulty-graded question banks / adaptive testing; timed attempts.
3. Task-hour estimation from actual student pace; calendar scheduling of parallel phases.
4. Evidence matching beyond exact tokens (aliases/embeddings) — carefully, without fabricated data.
5. Refresh-token/session management and login rate limiting (Phase 2 notes).
6. `roadmap_tasks` normalized collection if roadmaps grow; analytics dashboard endpoint from API spec (`/api/v1/analytics/dashboard`) not yet built.
7. Education-background signals once a validated mapping exists in the knowledge base.
