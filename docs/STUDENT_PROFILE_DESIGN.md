# CareerPilot AI — Student Profile Design (Phase 2)

## 1. Overview

Every registered user has exactly one `student_profiles` document linked by
`user_id` (the user's MongoDB `ObjectId`). The profile is created during
registration and managed through authenticated endpoints. Profile data is
private to its owner and is always resolved from the validated JWT — never from
client-supplied identifiers.

## 2. Data Model (`student_profiles`)

| Field | Type | Validation / Normalization | Default |
|-------|------|----------------------------|---------|
| `_id` | ObjectId | MongoDB generated; never returned raw | — |
| `user_id` | ObjectId | Owner's `users._id`; unique index `idx_student_profiles_user_id_unique` | from JWT user |
| `full_name` | string | 1–100 chars, whitespace collapsed; kept in sync with `users.full_name` | from user |
| `email` | string | Read-only copy of the account email; clients cannot change it via profile | from user |
| `college` | string | ≤ 150 chars, whitespace collapsed | `""` |
| `academic_branch` | string | ≤ 100 chars, whitespace collapsed | `""` |
| `current_year` | int / null | 1–8 | `null` |
| `education_level` | string | ≤ 100 chars, whitespace collapsed | `""` |
| `programming_languages` | list[str] | list of non-empty strings, trimmed, case-insensitively de-duplicated, ≤ 100 items, each ≤ 120 chars | `[]` |
| `technical_skills` | list[str] | same as above | `[]` |
| `skill_proficiency` | map[str, str] | keys normalized skill ids; values in `beginner`, `intermediate`, `advanced`, `unknown`; ≤ 100 entries; duplicates after key normalization are rejected | `{}` |
| `tools_and_frameworks` | list[str] | same list rules | `[]` |
| `projects` | list[object] | object `{title, description, technologies[], link}`; plain strings are coerced to `{title: str}`; ≤ 50 items; `link` must be `http(s)://` | `[]` |
| `certifications` | list[str] | same list rules | `[]` |
| `interests` | list[str] | same list rules | `[]` |
| `target_career` | string / null | whitespace collapsed, lowercased (e.g. `"full-stack-developer"`), ≤ 100 chars | `null` |
| `preferred_learning_path` | string / null | whitespace collapsed, lowercased, ≤ 100 chars | `null` |
| `career_preferences` | list[str] | same list rules | `[]` |
| `available_hours_per_week` | int | 0–40 | `0` |
| `learning_preferences` | string / null | ≤ 500 chars | `null` |
| `completed_courses` | list[str] | same list rules | `[]` |
| `assessment_ids` | list[str] | same list rules | `[]` |
| `learning_goals` | list[str] | same list rules | `[]` |
| `current_roadmap_id` | string / null | Managed by the roadmap service (`POST /api/v1/roadmaps/generate`) | absent / `null` |
| `created_at` | datetime (UTC) | Set once at creation | now |
| `updated_at` | datetime (UTC) | Bumped on every applied update | now |

### Skill identifier normalization

`normalize_skill_id` (in `app/schemas/profile.py`):

1. Trim, lowercase.
2. Replace whitespace runs with `-`; collapse repeated `-`.
3. Must match `^[a-z0-9][a-z0-9+#._-]{0,63}$`.

Examples: `"JavaScript"` → `javascript`; `"Node JS"` → `node-js`;
`"C++"` → rejected (does not match the allowed pattern); `"not a valid skill id!!"`
→ rejected with `422`.

### Proficiency levels

Allowed values are exactly: `beginner`, `intermediate`, `advanced`, `unknown`.
This matches the scoring engine (`app/ai_engine/recommendations/scoring.py`),
which counts only confirmed levels (`beginner`/`intermediate`/`advanced`) and
treats `unknown` as unassessed. Invalid levels (e.g. `"guru"`, numeric values)
are rejected with `422`.

## 3. Endpoints

Canonical routes (tag `profile`):

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/profile` | Return the caller's profile (`404` if missing) |
| PUT | `/api/v1/profile` | Update supplied non-null fields; omitted fields untouched |
| PATCH | `/api/v1/profile` | Partial update of supplied non-null fields |
| GET | `/api/v1/profile/completion` | Completion summary (12 required fields) |

Legacy aliases (tag `users`, same service layer and auth):

| Method | Path | Equivalent |
|--------|------|------------|
| GET | `/api/v1/users/profile` | `GET /api/v1/profile` |
| POST | `/api/v1/users/profile` | Update (same body as PATCH) |
| POST | `/api/v1/users/profile/completion` | Completion |
| POST | `/api/v1/users/career-preferences` | Update only career/learning preference fields; accepts legacy `preferences` key |

All of these require `Authorization: Bearer <token>`; without a valid token
they return `401` with the standard error envelope.

### Success response

```json
{
  "success": true,
  "data": {
    "id": "674...",
    "user_id": "674...",
    "full_name": "Asha Student",
    "email": "asha.student@example.com",
    "college": "Example Institute of Technology",
    "academic_branch": "CSE",
    "current_year": 3,
    "education_level": "undergrad",
    "programming_languages": ["Python", "JavaScript"],
    "technical_skills": ["MongoDB", "FastAPI"],
    "skill_proficiency": { "javascript": "intermediate", "python": "beginner" },
    "tools_and_frameworks": [],
    "projects": [],
    "certifications": [],
    "interests": [],
    "target_career": "full-stack-developer",
    "preferred_learning_path": null,
    "career_preferences": ["Full Stack Developer"],
    "available_hours_per_week": 15,
    "learning_preferences": "practical",
    "completed_courses": [],
    "assessment_ids": [],
    "learning_goals": [],
    "created_at": "2026-12-26T10:00:00Z",
    "updated_at": "2026-12-26T10:05:00Z"
  }
}
```

Notes:

- `_id` is converted to `id` by `serialize_document`; `password_hash` and
  `jwt_token_version` are always stripped, even if accidentally present.
- `user_id` is the owner's string id, kept for API consumers; it is not
  accepted as input.

## 4. Update Semantics (PUT and PATCH)

- Body model: `ProfileUpdate` with `extra="forbid"`. Sending `user_id`,
  `email`, `_id`, `created_at`, `updated_at`, or any unknown field returns
  `422 ERR_VALIDATION`. Identity cannot be tampered with via the profile body.
- Only fields that are **explicitly supplied and not `null`** are applied:
  `payload.model_dump(exclude_unset=True, exclude_none=True)`.
  - A `PUT` that only includes `{"college": "X"}` changes only `college`.
  - Sending `"academic_branch": null` is ignored and does **not** clear the
    stored value.
  - Sending `"programming_languages": []` **does** clear that list (empty list
    is an explicit value, not null).
- Unrelated fields are never overwritten with defaults or `null`.
- On apply:
  - `updated_at` is set to the current UTC time; `created_at` is unchanged.
  - If `full_name` changes, `users.full_name` is updated in the same request.
  - Queries filter by `{"user_id": current_user["_id"]}` (ownership).
- Missing profile handling:
  - `GET /api/v1/profile` → `404 ERR_NOT_FOUND`.
  - `GET /api/v1/profile/completion` → `200`, falling back to the user's
    `email`/`full_name` for identity fields.
  - `PUT`/`PATCH` → creates the profile bound to the authenticated user's
    `_id`. The unique index on `user_id` prevents duplicates; a concurrent
    insert race (`DuplicateKeyError`) falls back to an update.

## 5. Completion Calculation

`compute_profile_completion` counts 12 required fields:

1. `full_name`
2. `email`
3. `college`
4. `academic_branch`
5. `current_year` (must be > 0)
6. `education_level`
7. `programming_languages` (non-empty list)
8. `technical_skills` (non-empty list)
9. `skill_proficiency` (non-empty map)
10. `career_preferences` (non-empty list)
11. `target_career` (non-empty string)
12. `available_hours_per_week` (must be > 0)

A field is complete when it is a non-empty string/list/dict or a positive
number. `completion_percentage = round(completed / 12 * 100)`,
`is_complete` is true only when nothing is missing.

Example progression:

| State | Completed | Percentage |
|-------|-----------|------------|
| Just registered (`full_name`, `email`) | 2/12 | 17% |
| + college, branch, year, education level | 6/12 | 50% |
| + languages, technical skills, proficiency, preferences, target career, hours | 12/12 | 100% |

Response:

```json
{
  "success": true,
  "data": {
    "completion_percentage": 17,
    "completed_fields": ["full_name", "email"],
    "missing_fields": ["college", "academic_branch", "..."],
    "total_fields": 12,
    "is_complete": false
  }
}
```

## 6. Ownership and Security

- The owner is always `current_user["_id"]` from `get_current_user`
  (`app/core/dependencies.py`). The profile service accepts only that user
  document; no endpoint takes a profile or user id from the client.
- `get_profile_document`, `update_profile`, and `apply_profile_update` filter
  by `{"user_id": user["_id"]}`; a user can never read or modify another
  user's profile even by guessing ids.
- Tests cover two users (Alice/Bob): each sees only their own profile; Alice's
  attempts to send Bob's `user_id`/profile id are rejected (`422`) and never
  modify Bob's document (`tests/test_profile.py`).
- List fields reject non-string entries and blank strings; project links must
  be `http(s)` to avoid script-scheme injection (`javascript:` is rejected).
- Profile creation during registration is rolled back if it fails
  (`tests/test_auth.py::test_profile_creation_failure_rolls_back_user`).

## 7. Code Map

| File | Role |
|------|------|
| `app/schemas/profile.py` | `ProfileUpdate`, `ProjectItem`, `ProfileOut`, `ProfileCompletion`, normalizers, `REQUIRED_PROFILE_FIELDS` |
| `app/services/profile_service.py` | Document builders/defaults, ownership-scoped read/update, completion logic |
| `app/api/v1/profile.py` | Canonical `/api/v1/profile` routes |
| `app/api/v1/users.py` | Backward-compatible `/api/v1/users` aliases using the same service |
| `tests/test_profile.py` | Endpoint, validation, persistence, completion and cross-user tests |
