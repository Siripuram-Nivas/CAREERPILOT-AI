# CareerPilot AI — Database Schema (As Built, Phase 2)

This document describes the MongoDB schema that the code actually reads and
writes after Phase 2. It supersedes any conflicting earlier design notes in
`DATABASE_DESIGN.md` (for example, in this implementation `users._id` is a
MongoDB `ObjectId`, whereas some earlier drafts used a string `user_id`).

## 1. Configuration and Lifecycle

| Setting | Default | Notes |
|---------|---------|-------|
| `MONGODB_URI` | `mongodb://localhost:27017` | Passed to Motor (async) and PyMongo (sync) |
| `DATABASE_NAME` | `careerpilot` | Selected on both clients |
| `MONGODB_SERVER_SELECTION_TIMEOUT_MS` | `3000` | Connect + server selection timeout |

`app/database/connection.py` owns:

- one shared `AsyncIOMotorClient` / database for FastAPI requests (`get_db`),
- one shared `MongoClient` / database for scripts (`get_sync_db`),
- `ping_database()` / `ping_database_sync()` — execute a real `admin.command("ping")`;
  return `True` only when the server answered,
- `init_db()` — lifespan startup: real ping, then awaits
  `create_indexes_async(get_db())`; returns `False` (degraded mode) when
  MongoDB is unreachable instead of crashing,
- `close_mongodb_client()` — closes both clients and resets cached globals.

The health endpoint (`GET /api/v1/health`) reports `database.status =
"connected"` **only** if the awaited ping succeeds; otherwise it returns
`status: "degraded"`, `database.status: "disconnected"`. Database operations
that raise `PyMongoError` are translated to `503 ERR_DATABASE_UNAVAILABLE` by
the global exception handler; raw driver errors are never returned.

Indexes are declared once in `app/database/schemas.py::INDEX_SPECS` and created
idempotently with PyMongo/Motor `create_index` (existing indexes with the same
name/options are a no-op). The seed command also ensures indexes.

> **Validation model:** document validation is enforced in the application
> layer (Pydantic `extra="forbid"` on auth/profile inputs, normalization
> functions, ownership filters) plus unique indexes. No MongoDB
> `$jsonSchema` collection validators are configured in Phase 2.

## 2. Collections Overview

| Collection | Purpose | Written by |
|------------|---------|-----------|
| `users` | Student accounts, credentials hash, token version | `auth.py` |
| `student_profiles` | 1:1 profile per user | `profile_service.py` |
| `careers` | Demonstration career definitions (3 seeded) | `seed.py` (custom records preserved) |
| `skills` | Demonstration skill definitions (18 seeded) | `seed.py` |
| `assessments` | Per-user assessment results | `assessments.py` |
| `roadmaps` | Per-user generated roadmaps (tasks embedded) | `roadmaps.py` |
| `roadmap_tasks` | **Deprecated/unused since Phase 4** (embedded tasks are canonical — see ROADMAP_DATA_MODEL.md); index specs removed, no code reads/writes it | — |
| `progress` | Per-user learning progress records | `progress.py` |
| `recommendation_history` | Per-user recommendation runs | `recommendations.py` |
| `refresh_tokens` | Hashed rotating refresh tokens (Phase 4) | `refresh_token_service.py` |
| `ai_execution_logs` | Indexed for AI logging; not populated in Phase 2 | — |

## 3. Collection Details

### 3.1 `users`

| Field | Type | Notes |
|-------|------|-------|
| `_id` | ObjectId | Primary key; exposed as string `id` only |
| `email` | string | Normalized lowercase; **unique** |
| `full_name` | string | Kept in sync when the profile's full name changes |
| `password_hash` | string | bcrypt hash (cost 12); never returned or logged |
| `is_active` | bool | `false` → login rejected generically, tokens rejected with 403 |
| `jwt_token_version` | int | Starts at `0`; `$inc` on logout; compared with JWT `ver` |
| `created_at` | datetime (UTC) | |
| `updated_at` | datetime (UTC) | |

Never serialized to clients: `password_hash`, `jwt_token_version`, raw `_id`.

### 3.2 `student_profiles`

| Field | Type | Notes |
|-------|------|-------|
| `_id` | ObjectId | |
| `user_id` | ObjectId | References `users._id`; **unique** (1:1) |
| `full_name`, `email` | string | Copied from user at creation; `full_name` syncs on update; `email` immutable here |
| `college`, `academic_branch`, `education_level` | string | Default `""` |
| `current_year` | int \| null | 1–8 |
| `programming_languages`, `technical_skills`, `tools_and_frameworks`, `certifications`, `interests`, `career_preferences`, `completed_courses`, `assessment_ids`, `learning_goals` | array[string] | Default `[]`; de-duplicated, trimmed |
| `skill_proficiency` | object | `skill_id -> beginner/intermediate/advanced/unknown` |
| `projects` | array[object] | `{title, description, technologies: [string], link?: "http(s)://..."}` |
| `target_career`, `preferred_learning_path` | string \| null | Lowercased slugs/text |
| `available_hours_per_week` | int | 0–40, default 0 |
| `learning_preferences` | string \| null | ≤ 500 chars |
| `current_roadmap_id` | string | Added when a roadmap is generated |
| `created_at`, `updated_at` | datetime (UTC) | `created_at` immutable; `updated_at` bumped on applied updates |

### 3.3 `skills` (demonstration seed)

Upsert key: `skill_id` (unique).

| Field | Type | Notes |
|-------|------|-------|
| `skill_id` | string | e.g. `javascript`, `nodejs`, `rest-api`, `machine-learning-fundamentals` |
| `name`, `category`, `description` | string | Educational content |
| `proficiency_levels` | object | `{beginner, intermediate, advanced}` descriptions |
| `prerequisite_skills` | array[string] | Skill ids; validated to exist in the seed set |
| `related_skills` | array[string] | |
| `difficulty_weight` | number | 2–9 in seed |
| `is_active` | bool | `true` |
| `is_demonstration_data` | bool | Always `true` for seeded records |
| `data_source` | string | `"CareerPilot AI educational demonstration seed"` |
| `seed_version` | string | `"phase2-2026.1"` |
| `created_at`, `updated_at` | datetime (UTC) | `created_at` set only on insert (`$setOnInsert`) |

### 3.4 `careers` (demonstration seed)

Upsert key: `career_id` (unique). Seeded ids: `full-stack-developer`,
`data-analyst`, `ai-ml-engineer`.

| Field | Type | Notes |
|-------|------|-------|
| `career_id` | string | Stable id |
| `title`, `description` | string | e.g. `"Full Stack Developer"` |
| `required_skills` | array[object] | `{skill_id, name, required_proficiency, weight, prerequisites[]}`; levels are confirmed (`beginner/intermediate/advanced`) |
| `skill_proficiency_expectations` | object | `skill_id -> required_proficiency` |
| `preferred_skills` | array | `[]` in seed |
| `learning_prerequisites` | array | `[]` in seed |
| `learning_tasks` | array[object] | `{task_id, skill_id, title, description, estimated_hours, prerequisites[] (task ids), order}` |
| `recommended_resources` | array | `[]` — no external URLs are invented |
| `suggested_projects` | array[string] | Educational project ideas |
| `assessment_requirements` | array | `[]` |
| `estimated_total_hours` | number | Sum of task `estimated_hours` |
| `is_active` | bool | `true` |
| `is_demonstration_data`, `data_source`, `seed_version` | | Same labeling as skills |
| `created_at`, `updated_at` | datetime (UTC) | |

### 3.5 `assessments`

Written by `POST /api/v1/assessments`; every query filters by
`student_id = current_user["_id"]`. The Phase 3 question bank is server-side
code data (`app/ai_engine/assessments/question_bank.py`), not a collection —
answer keys therefore never live in an API-readable collection.

| Field | Type | Notes |
|-------|------|-------|
| `assessment_id` | string | `assessment-<uuid4hex>` |
| `student_id` | ObjectId | Owner; stripped from API responses |
| `assessment_type` | string | Default `skill_assessment` |
| `skill_id` | string \| null | Normalized lowercase |
| `score`, `max_score` | number \| null | `score <= max_score` enforced |
| `result` | string \| null | e.g. `pass` |
| `notes` | string \| null | |
| `percentage`, `passed`, `suggested_proficiency` | | Phase 3 quiz attempts (`POST /assessments/submit`), server-scored |
| `answers` | array[object] | `{question_id, selected_index, correct_index, is_correct, explanation}`; `correct_index` is stripped by every serializer |
| `taken_at`, `created_at`, `updated_at` | datetime (UTC) | |

### 3.6 `roadmaps`

Written by `POST /api/v1/roadmaps/generate`; ownership fields `student_id` and
`created_by` are both the authenticated user's `ObjectId`. Queries filter by
`{"roadmap_id": ..., "student_id": user["_id"]}`.

| Field | Type | Notes |
|-------|------|-------|
| `roadmap_id` | string | `roadmap-<uuid4hex>` |
| `student_id`, `created_by` | ObjectId | Owner |
| `career_id` | string | Target career id |
| `target_career` | string | Career id (backward-compatible field) |
| `career_title` | string | Human title |
| `roadmap_name` | string | e.g. `"Full Stack Developer Roadmap"` |
| `tasks` | array[object] | Embedded tasks: `task_id`, `skill_id`, `title`, `description`, `required_skills[]`, `estimated_duration`, `estimated_hours`, `estimated_weeks`, `prerequisite_task_ids[]`, `satisfied_prerequisite_task_ids[]`, `sequence_position`, `phase_number`, `can_start_immediately`, `task_kind` (`learning_task`/`mini_project`/`major_project`), `learning_objectives[]`, `practical_assignment`, `mini_project`, `major_project`, `completion_criteria[]`, `current_proficiency`, `required_proficiency`, `priority`, `completion_status` (`not_started`/`in_progress`/`complete`), `recommended_resources[]` |
| `phases` | array[object] | Phase 3: dependency-depth groups `{phase_number, title, task_ids[], skill_ids[], estimated_hours, depends_on_phase_numbers[], can_run_in_parallel}` |
| `milestones` | array[object] | Phase 3: one per phase `{milestone_id, phase_number, title, task_ids[], skill_ids[], criteria[]}` |
| `already_mastered_tasks` | array[object] | Phase 3: tasks skipped because proficiency already meets the requirement |
| `sequence_valid`, `warnings` | bool / array | Phase 3: cycle detection outcome |
| `schedule` | object \| null | Phase 4: weekly allocation from `scheduling_service` (recomputed by `POST /roadmaps/{id}/schedule`; tasks themselves unchanged) |
| `total_estimated_hours` | number | |
| `available_hours_per_week` | int | Request value, profile value, or 10 |
| `generated_at`, `created_at`, `updated_at` | datetime (UTC) | |

`student_profiles.current_roadmap_id` points at the latest roadmap.

Since Phase 4 the embedded `tasks` array is the canonical (only) task store;
the former `roadmap_tasks` collection/indexes are deprecated and unused
(see `ROADMAP_DATA_MODEL.md`).

### 3.7 `progress`

| Field | Type | Notes |
|-------|------|-------|
| `progress_id` | string | `progress-<uuid4hex>` |
| `student_id` | ObjectId | Owner; stripped from responses |
| `task_id` | string | Required |
| `roadmap_id` | string \| null | |
| `completion_status` | string | Enum-validated since Phase 3 (`not_started`/`in_progress`/`complete`) |
| `completion_percentage` | number \| null | 0–100 |
| `status` | string | Mirrors completion status |
| `skill_id` | string \| null | Phase 3: linked skill when synced from a roadmap task |
| `source` | string | Phase 3: `progress_api` or `roadmap_task_update` |
| `notes` | string \| null | |
| `recorded_at`, `created_at`, `updated_at` | datetime (UTC) | |

### 3.8 `recommendation_history`

One document per `POST /api/v1/recommendations` run.

| Field | Type | Notes |
|-------|------|-------|
| `analysis_id` | string | `analysis-<uuid4hex>`; **unique** |
| `student_id` | ObjectId | Owner |
| `algorithm_version` | string | `structured-engine-v2` since Phase 3 (older docs keep v1) |
| `weights` | object | Phase 3: scoring weights used for the run |
| `available_hours_per_week` | int | Effective hours used |
| `recommendations` | array[object] | `{career_id, career_title, match_score, compatibility_score, skill_score, score_breakdown, top_priority_gaps[], matched_skills[], missing_skills[]}` (Phase 3 fields added; older entries lack them and the history serializer falls back to `match_score`) |
| `created_at` | datetime (UTC) | |

`GET /api/v1/recommendations/history` flattens entries into one item per
career recommendation and filters by `student_id = current_user["_id"]`.

### 3.9 `ai_execution_logs`

Indexed (`request_id` unique, `user_id`, `created_at`, `algorithm`) but not
written in Phase 2. Reserved for AI algorithm execution telemetry.

## 4. Index Specifications (authoritative: `INDEX_SPECS`)

| Collection | Index name | Keys | Options |
|------------|------------|------|---------|
| `users` | `idx_users_email_unique` | `email` asc | unique |
| `student_profiles` | `idx_student_profiles_user_id_unique` | `user_id` asc | unique |
| `student_profiles` | `idx_student_profiles_skills` | `technical_skills` asc | |
| `student_profiles` | `idx_student_profiles_career_prefs` | `career_preferences` asc | |
| `careers` | `idx_careers_career_id_unique` | `career_id` asc | unique |
| `careers` | `idx_careers_is_active` | `is_active` asc | |
| `skills` | `idx_skills_skill_id_unique` | `skill_id` asc | unique |
| `skills` | `idx_skills_category` | `category` asc | |
| `assessments` | `idx_assessments_student_id` | `student_id` asc | |
| `assessments` | `idx_assessments_skill_id` | `skill_id` asc | |
| `assessments` | `idx_assessments_assessment_type` | `assessment_type` asc | |
| `roadmaps` | `idx_roadmaps_career_id` | `career_id` asc | |
| `roadmaps` | `idx_roadmaps_is_default` | `is_default` asc | |
| `progress` | `idx_progress_student_id` | `student_id` asc | |
| `progress` | `idx_progress_task_id` | `task_id` asc | |
| `recommendation_history` | `idx_rec_history_student_id` | `student_id` asc | |
| `recommendation_history` | `idx_rec_history_analysis_id` | `analysis_id` asc | unique |
| `recommendation_history` | `idx_rec_history_created_at` | `created_at` desc | |
| `ai_execution_logs` | `idx_ai_logs_request_id` | `request_id` asc | unique |
| `ai_execution_logs` | `idx_ai_logs_user_id` | `user_id` asc | |
| `ai_execution_logs` | `idx_ai_logs_created_at` | `created_at` desc | |
| `ai_execution_logs` | `idx_ai_logs_algorithm` | `algorithm` asc | |

| `assessments` | `idx_assessments_student_taken` | `student_id` asc, `taken_at` desc | (Phase 3) |
| `roadmaps` | `idx_roadmaps_student_id` | `student_id` asc | (Phase 3) |
| `progress` | `idx_progress_roadmap_id` | `roadmap_id` asc | (Phase 3) |
| `refresh_tokens` | `idx_refresh_tokens_hash_unique` | `token_hash` asc | unique (Phase 4) |
| `refresh_tokens` | `idx_refresh_tokens_user_id` | `user_id` asc | (Phase 4) |

Twenty-seven indexes total (25 Phase 2 + 3 Phase 3 ownership/history − 3 removed `roadmap_tasks` + 2 Phase 4 `refresh_tokens`). Removed rows: `idx_roadmap_tasks_*` (collection deprecated, ROADMAP_DATA_MODEL.md). Phase 1 defined invalid `unique_name=` keyword
arguments; these were replaced by `name=` + `unique=True` in Phase 2.

## 5. Relationships

```
users (_id) ──1:1── student_profiles.user_id
   │
   ├──1:N── assessments.student_id
   ├──1:N── roadmaps.student_id / created_by
   │            └── tasks embedded (no roadmap_tasks docs in Phase 2)
   ├──1:N── progress.student_id
   └──1:N── recommendation_history.student_id

careers.required_skills[].skill_id ──N:1── skills.skill_id
careers.learning_tasks[].skill_id  ──N:1── skills.skill_id
skills.prerequisite_skills[]       ──N:N── skills.skill_id
```

Referential integrity is enforced in application logic (the seed refuses
unknown ids in tests; ownership filters use the JWT user's `ObjectId`). MongoDB
does not enforce foreign keys.

## 6. Seed Data and Idempotency

Command (from `backend/`):

```bash
python -m app.database.seed
```

Behavior (`app/database/seed.py::run_seed`):

- Real ping first; if MongoDB is unreachable the command prints a clear error
  naming `MONGODB_URI`/`DATABASE_NAME` and exits with code `1` (never uses an
  in-memory substitute).
- Ensures indexes, then issues `bulk_write` of `UpdateOne(..., upsert=True)`
  operations keyed by `skill_id` (18) and `career_id` (3).
- `$set` refreshes seeded fields and `updated_at`; `$setOnInsert` sets
  `created_at` once. Re-running never duplicates documents and preserves
  `created_at`.
- Only the documented seed identifiers are touched. Custom skills/careers are
  never deleted or modified.
- **No users or student profiles are seeded**, keeping demonstration content
  strictly separate from real accounts.
- All seeded documents carry `is_demonstration_data: true`, `data_source`, and
  `seed_version`; career `recommended_resources` is empty and the seed content
  contains no URLs.

## 7. Serialization Rules (`serialize_document`)

- `_id` → `id` only when `include_id=True`; raw `_id` is never returned.
- Nested `ObjectId` values → strings; datetimes are serialized by Pydantic to
  ISO-8601.
- `password_hash`, `jwt_token_version`, `token_version` are always removed.
- Owner ids (`student_id`) are additionally stripped from assessment/progress
  responses; `user_id` on a profile response is the caller's own id.

## 8. Setup Checklist

1. Start MongoDB locally (`mongodb://localhost:27017`) or create an Atlas
   cluster; copy `backend/.env.example` to `backend/.env` and set
   `MONGODB_URI`, `DATABASE_NAME`, and a strong `JWT_SECRET`.
2. From `backend/`: `python -m app.database.seed` → expect 18 skills and 3
   careers upserted (second run: 0 upserted, 18/3 matched).
3. Run the backend; startup pings MongoDB and creates indexes. `GET
   /api/v1/health` should report `healthy` / `connected`.
4. Register a user and confirm in MongoDB that `users` has one bcrypt-hashed
   document and `student_profiles` has exactly one matching document.
