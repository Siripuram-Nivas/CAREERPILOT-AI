# CareerPilot AI - Database Design

## 1. Overview

Uses MongoDB for structured application data. Chroma has its own persistent storage for vector embeddings and metadata, separate from MongoDB.

## 2. MongoDB Collections

### 2.1 `users`

Authentication and account management.

| Field | Type | Description |
|-------|------|-------------|
| `_id` | ObjectId | Primary key |
| `email` | String (unique) | User email address |
| `password_hash` | String | Hashed password (bcrypt) |
| `jwt_token_version` | Number | For token invalidation |
| `created_at` | Date | Account creation timestamp |
| `updated_at` | Date | Last update timestamp |

**Indexes:** `email` (unique)

### 2.2 `student_profiles`

Student career profile with skills, preferences, and progress.

| Field | Type | Description |
|-------|------|-------------|
| `_id` | ObjectId | Primary key |
| `user_id` | ObjectId | Reference to `users` collection |
| `full_name` | String | Student's full name |
| `education_level` | String | undergrad, grad, etc. |
| `college` | String | College/university name |
| `academic_branch` | String | CSE, ECE, etc. |
| `current_year` | Integer | 1-4 |
| `technical_skills` | Array[String] | List of technical skill names |
| `skill_proficiency` | Map<String, String> | skill_id -> proficiency (beginner/intermediate/advanced/unknown) |
| `programming_languages` | Array[String] | List of programming languages |
| `interests` | Array[String] | Student's stated interests |
| `projects` | Array[Object] | Project entries |
| `career_preferences` | Array[String] | Preferred career types |
| `available_hours_per_week` | Integer | 1-40 |
| `learning_preferences` | String | visual, reading, practical, etc. |
| `assessment_results` | Array[Object] | Assessment records |
| `created_at` | Date | Profile creation |
| `updated_at` | Date | Last update |

**Validation:**
- `skill_proficiency` values must be from: beginner, intermediate, advanced, unknown
- `available_hours_per_week` min 1, max 40

**Indexes:** `user_id` (unique), `technical_skills`, `career_preferences`

### 2.3 `careers`

Career knowledge base entries.

| Field | Type | Description |
|-------|------|-------------|
| `_id` | ObjectId | Primary key |
| `career_id` | String (unique) | Identifier like "full-stack-developer" |
| `title` | String | Career title |
| `description` | Text | Career description |
| `required_skills` | Array[Object] | Required skill objects |
| `preferred_skills` | Array[String] | Preferred but not mandatory skills |
| `skill_proficiency_expectations` | Map<String, String> | skill_id -> expected proficiency |
| `learning_prerequisites` | Array[String] | Prerequisite skill or task IDs |
| `recommended_resources` | Array[Object] | Resource entries (title, type, url, description) |
| `suggested_projects` | Array[String] | Project suggestions |
| `assessment_requirements` | Array[String] | Required assessments |
| `is_active` | Boolean | Whether this career is active in the system |
| `created_at` | Date | Created timestamp |
| `updated_at` | Date | Last update |

**Indexes:** `career_id` (unique), `is_active`

### 2.4 `skills`

Skill definitions and metadata.

| Field | Type | Description |
|-------|------|-------------|
| `_id` | ObjectId | Primary key |
| `skill_id` | String (unique) | Identifier like "javascript" |
| `name` | String | Skill name |
| `category` | String | Frontend, Backend, Data, AI, etc. |
| `description` | Text | Skill description |
| `proficiency_levels` | Map[String, String] | Level -> description |
| `prerequisite_skills` | Array[String] | Skill IDs that must be learned first |
| `related_skills` | Array[String] | Complementary skills |
| `difficulty_weight` | Number | Weight for scoring (1-10) |
| `is_active` | Boolean | Whether skill is active |

**Indexes:** `skill_id` (unique), `category`, `prerequisite_skills`

### 2.5 `assessments`

Assessment results and evidence.

| Field | Type | Description |
|-------|------|-------------|
| `_id` | ObjectId | Primary key |
| `student_id` | ObjectId | Reference to `student_profiles` |
| `assessment_type` | String | Technical test, coding challenge, quiz, etc. |
| `skill_id` | String | Skill being assessed |
| `score` | Number (0-100) | Assessment score |
| `max_score` | Number | Maximum possible score |
| `result` | String | pass, fail, partial |
| `evidence` | Text | Optional notes or artifacts |
| ` taken_at` | Date | When assessment was taken |
| `created_at` | Date | Record creation |

**Indexes:** `student_id`, `skill_id`, `assessment_type`

### 2.6 `roadmaps`

Learning roadmaps for target careers.

| Field | Type | Description |
|-------|------|-------------|
| `_id` | ObjectId | Primary key |
| `career_id` | String | Reference to career |
| `roadmap_name` | String | Name of the roadmap |
| `description` | Text | Roadmap description |
| `is_default` | Boolean | Whether this is the default roadmap for the career |
| `created_at` | Date | Created timestamp |

**Indexes:** `career_id`, `is_default`

### 2.7 `roadmap_tasks`

Individual learning tasks within roadmaps.

| Field | Type | Description |
|-------|------|-------------|
| `_id` | ObjectId | Primary key |
| `roadmap_id` | ObjectId | Reference to `roadmaps` |
| `task_id` | String (unique within roadmap) | Task identifier |
| `title` | String | Task title |
| `description` | Text | Task description |
| `required_skills` | Array[String] | Skills needed for this task |
| `estimated_duration` | Integer | Estimated hours to complete |
| `prerequisite_task_ids` | Array[String] | Task IDs that must be completed first |
| `priority` | Integer | 1-10, where 1 is highest priority |
| `completion_status` | String | not_started, in_progress, complete |
| `resources` | Array[Object] | Recommended resources |
| `created_at` | Date | Created timestamp |
| `updated_at` | Date | Last update |

**Indexes:** `roadmap_id`, `task_id`, `prerequisite_task_ids`, `completion_status`

### 2.8 `progress`

Task completion progress tracking.

| Field | Type | Description |
|-------|------|-------------|
| `_id` | ObjectId | Primary key |
| `student_id` | ObjectId | Reference to `student_profiles` |
| `task_id` | String | Reference to roadmap task |
| `completed_at` | Date | When task was completed |
| `time_spent_minutes` | Integer | Time spent on task |
| `notes` | Text | Optional student notes |
| `created_at` | Date | Record creation |

**Indexes:** `student_id`, `task_id`, `completed_at`

### 2.9 `recommendation_history`

Record of all career recommendations.

| Field | Type | Description |
|-------|------|-------------|
| `_id` | ObjectId | Primary key |
| `student_id` | ObjectId | Reference to `student_profiles` |
| `analysis_id` | String | Unique analysis identifier |
| `career_id` | String | Recommended career ID |
| `match_score` | Number (0-100) | Match score |
| `matched_skills` | Array[String] | Skills the student has that match |
| `missing_skills` | Array[String] | Key missing skills |
| `explanation` | Text | Recommendation explanation |
| `sources_retrieved` | Number | Number of RAG documents retrieved |
| `algorithm_version` | String | Version of recommendation engine |
| `created_at` | Date | When recommendation was generated |

**Indexes:** `student_id`, `analysis_id`, `created_at`

### 2.10 `ai_execution_logs`

Logs of AI algorithm executions for observability and debugging.

| Field | Type | Description |
|-------|------|-------------|
| `_id` | ObjectId | Primary key |
| `request_id` | String | Correlation ID |
| `user_id` | ObjectId | Authenticated user (or null for anonymous) |
| `endpoint` | String | API endpoint invoked |
| `algorithm` | String | AI module executed |
| `execution_duration_ms` | Number | How long the algorithm ran |
| `status` | String | success, error, partial |
| `error_category` | String | Classification of error (or null) |
| `metadata` | Map[String, Any] | Additional algorithm-specific data |
| `created_at` | Date | When execution completed |

**Indexes:** `request_id` (unique), `user_id`, `created_at`, `algorithm`

## 3. Relationships

**Primary relationships using stable identifiers:**

- `users._id` → `student_profiles.user_id` (one-to-one)
- `careers._id` → `roadmaps.career_id` (one-to-many)
- `roadmaps._id` → `roadmap_tasks.roadmap_id` (one-to-many)
- `student_profiles._id` → `assessments.student_id` (one-to-many)
- `student_profiles._id` → `progress.student_id` (one-to-many)
- `student_profiles._id` → `recommendation_history.student_id` (one-to-many)
- `student_profiles._id` → `ai_execution_logs.user_id` (one-to-many, optional)

**No circular dependencies.** All relationships use explicit ObjectId references.

## 4. Indexes

**Frequently queried fields:**

1. `users.email` - Unique index for authentication
2. `student_profiles.user_id` - Unique index for profile lookups
3. `careers.career_id` - Unique index for career queries
4. `careers.is_active` - For filtering active careers
5. `student_profiles.technical_skills` - For skill-based searches
6. `careers.required_skills` - For matching queries
7. `roadmap_tasks.prerequisite_task_ids` - For planning algorithms
8. `progress.student_id` - For progress tracking
9. `recommendation_history.student_id` - For recommendation history

## 5. Seed Scripts

**Purpose:** Initialize the database with career knowledge base, skills, and sample data.

**Requirements:**
- Idempotent where possible (re-running doesn't duplicate data)
- Synthetic sample students labeled clearly for development/demos
- Never silently mix sample students with real user accounts

**Seed Data Categories:**
1. Initial career roles (Full Stack Developer, Data Analyst, AI/ML Engineer)
2. Skill definitions with categories and proficiency levels
3. Skill requirements for each career
4. Prerequisite relationships
5. Sample learning tasks for each career pathway
6. Approved knowledge documents for RAG

**Seed Script Location:** `backend/data/seed/`

**Example Seed Script Structure:**
```python
# seed_careers.py - Idempotent
def seed_careers(db):
    careers = [
        {
            "career_id": "full-stack-developer",
            "title": "Full Stack Developer",
            "required_skills": [...],
            ...
        },
        ...
    ]
    for career in careers:
        db.careers.update_one(
            {"career_id": career["career_id"]},
            {"$set": career},
            upsert=True
        )
```

## 6. Chroma Vector Store

**Separate from MongoDB.**

- Stores: Document embeddings and their metadata
- Persistent directory: `backend/chroma_db/`
- Collection names organized by knowledge source type
- Metadata tracked: source_title, source_type, version, ingestion_timestamp

**Collections:**
- `careers` - Career role descriptions and requirements
- `skills` - Skill definitions and proficiency descriptions
- `roadmaps` - Learning roadmap text
- `resources` - Course and learning resource metadata

## 7. Data Validation

**Application-level validation** using Pydantic models for all API requests/responses.

**Database-level validation** using MongoDB schema validation where appropriate.

**Never trust client-provided data** without validation.

**Passwords:** Never stored plaintext. Always hashed with bcrypt before saving to `users` collection.

## 8. Migration Considerations

- All schema changes should maintain backward compatibility
- New fields should have defaults for existing documents
- Migration scripts in `backend/data/migrations/`
- Test migrations with synthetic data before applying to production