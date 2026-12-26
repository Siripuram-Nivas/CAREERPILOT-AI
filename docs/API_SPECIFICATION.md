# CareerPilot AI - API Specification

## 1. Versioning

All endpoints are versioned at `/api/v1/`. Future versions will be `/api/v2/` etc.

## 2. Base URL

- Development: `http://localhost:8000/api/v1`
- Production: Determined by deployment

## 3. Response Format

### Successful Response
```json
{
  "success": true,
  "data": { ... },
  "metadata": { ... }
}
```

### Error Response
```json
{
  "success": false,
  "error": {
    "code": "ERR_XXXX",
    "message": "Human-readable error message",
    "details": { ... optional ... }
  }
}
```

### Not Found Response
```json
{
  "success": false,
  "error": {
    "code": "ERR_NOT_FOUND",
    "message": "Resource not found"
  }
}
```

### Validation Error Response
```json
{
  "success": false,
  "error": {
    "code": "ERR_VALIDATION",
    "message": "Validation failed",
    "details": {
      "field": ["Error message for each field"]
    }
  }
}
```

## 4. Authentication Endpoints

### POST /api/v1/auth/register

Register a new student account.

**Request:**
```json
{
  "email": "student@example.com",
  "password": "SecurePassword123",
  "full_name": "Student Name",
  "education_level": "undergrad",
  "college": "Example University",
  "academic_branch": "CSE"
}
```

**Response (201):**
```json
{
  "success": true,
  "data": {
    "user_id": "object_id_string",
    "email": "student@example.com",
    "token": "jwt_token_string"
  }
}
```

**Errors:**
- 400: Email already registered, password too weak, validation errors
- 422: Validation errors

### POST /api/v1/auth/login

Authenticate a student login.

**Request:**
```json
{
  "email": "student@example.com",
  "password": "SecurePassword123"
}
```

**Response (200):**
```json
{
  "success": true,
  "data": {
    "user_id": "object_id_string",
    "email": "student@example.com",
    "token": "jwt_token_string",
    "expires_in": 1440  // minutes
  }
}
```

**Errors:**
- 401: Invalid credentials

### POST /api/v1/auth/logout

Invalidate the current JWT token.

**Response (200):**
```json
{
  "success": true,
  "message": "Logged out successfully"
}
```

### GET /api/v1/auth/me

Get current authenticated user information.

**Response (200):**
```json
{
  "success": true,
  "data": {
    "user": {
      "_id": "object_id_string",
      "email": "student@example.com"
    },
    "profile": {
      "_id": "object_id_string",
      "full_name": "Student Name",
      "skill_proficiency": {...}
    }
  }
}
```

**Errors:**
- 401: No valid authentication token provided

## 5. Student Endpoints

### GET /api/v1/profile

Get the authenticated student's profile.

**Response (200):**
```json
{
  "success": true,
  "data": { ... student profile data ... }
}
```

### PUT /api/v1/profile

Update the authenticated student's profile.

**Request:**
```json
{
  "full_name": "Updated Name",
  "available_hours_per_week": 15,
  "learning_preferences": "practical"
}
```

**Response (200):**
```json
{
  "success": true,
  "data": { ... updated profile ... }
}
```

**Errors:**
- 400: Validation errors
- 401: Not authenticated

## 6. Career Endpoints

### GET /api/v1/careers

Get all available careers in the knowledge base.

**Response (200):**
```json
{
  "success": true,
  "data": [
    {
      "career_id": "full-stack-developer",
      "title": "Full Stack Developer",
      "is_active": true
    }
  ]
}
```

### GET /api/v1/careers/{career_id}

Get detailed information for a specific career.

**Response (200):**
```json
{
  "success": true,
  "data": {
    "career_id": "full-stack-developer",
    "title": "Full Stack Developer",
    "description": "...",
    "required_skills": [...],
    "preferred_skills": [...],
    "skill_proficiency_expectations": {...},
    "learning_prerequisites": [...],
    "recommended_resources": [...],
    "suggested_projects": [...],
    "assessment_requirements": [...]
  }
}
```

**Errors:**
- 404: Career not found

## 7. Recommendation Endpoints

### POST /api/v1/recommendations

Get AI-powered career recommendations.

**Request:**
```json
{
  "target_preferences": ["Full Stack Developer", "Data Analyst"],
  "available_hours_per_week": 10
}
```

**Important:** Do not trust client-provided identity fields. Resolve the student using the authenticated session.

**Response (200):**
```json
{
  "success": true,
  "data": {
    "recommendations": [
      {
        "career_id": "full-stack-developer",
        "career_title": "Full Stack Developer",
        "match_score": 78,
        "matched_skills": ["JavaScript", "HTML"],
        "missing_skills": ["React", "Node.js"],
        "explanation": "The student has relevant frontend fundamentals but needs backend and framework experience.",
        "supporting_sources": []
      }
    ],
    "analysis_id": "unique-analysis-id-current-timestamp"
  }
}
```

**Errors:**
- 400: Invalid target preferences, validation errors
- 401: Not authenticated

### GET /api/v1/recommendations/history

Get the recommendation history for the authenticated student.

**Response (200):**
```json
{
  "success": true,
  "data": [
    {
      "analysis_id": "unique-id-1",
      "career_id": "full-stack-developer",
      "career_title": "Full Stack Developer",
      "match_score": 78,
      "created_at": "2024-01-15T10:30:00Z"
    }
  ]
}
```

## 8. Skill Gap Analysis Endpoints

### GET /api/v1/skills

Get all skill definitions from the knowledge base.

**Response (200):**
```json
{
  "success": true,
  "data": [
    {
      "skill_id": "javascript",
      "name": "JavaScript",
      "category": "Frontend",
      "proficiency_levels": {"beginner": "...", "intermediate": "...", "advanced": "..."}
    }
  ]
}
```

### POST /api/v1/skill-gaps/analyze

Analyze skill gaps for a target career.

**Request:**
```json
{
  "target_career_id": "full-stack-developer"
}
```

**Important:** Student identity resolved from authenticated session.

**Response (200):**
```json
{
  "success": true,
  "data": {
    "student_skills": [
      {
        "skill_id": "javascript",
        "current_proficiency": "intermediate",
        "required_proficiency": "advanced",
        "gap": "advanced-intermediate",
        "priority": "high",
        "prerequisite_dependencies": [],
        "recommended_learning_task": "task_id_1"
      }
    ],
    "all_gaps": [...],
    "summary": {
      "total_skills": 7,
      "skills_with_gaps": 4,
      "average_gap_severity": "medium"
    }
  }
}
```

**Errors:**
- 404: Target career not found
- 401: Not authenticated

## 9. Roadmap Endpoints

### POST /api/v1/roadmaps/generate

Generate a personalized learning roadmap.

**Request:**
```json
{
  "target_career_id": "full-stack-developer",
  "available_hours_per_week": 10
}
```

**Response (200):**
```json
{
  "success": true,
  "data": {
    "roadmap_id": "unique-id",
    "roadmap_name": "Full Stack Developer Roadmap",
    "target_career": "Full Stack Developer",
    "tasks": [
      {
        "task_id": "task_1",
        "title": "JavaScript Fundamentals",
        "description": "...",
        "required_skills": ["JavaScript"],
        "estimated_duration": 40,
        "prerequisite_task_ids": [],
        "priority": 1,
        "completion_status": "not_started",
        "recommended_resources": [...]
      }
    ],
    "total_estimated_hours": 200,
    "generated_at": "2024-01-15T10:30:00Z"
  }
}
```

**Errors:**
- 404: Career not found
- 401: Not authenticated

### GET /api/v1/roadmaps/current

Get the current/active roadmap for the authenticated student.

**Response (200):**
```json
{
  "success": true,
  "data": {
    "roadmap_id": "unique-id",
    "roadmap_name": "...",
    "target_career": "...",
    "tasks": [...],
    "completion_percentage": 25,
    "completed_tasks": 5,
    "total_tasks": 20
  }
}
```

### PATCH /api/v1/roadmaps/tasks/{task_id}

Mark a task as complete or update its status.

**Request:**
```json
{
  "completion_status": "complete"
}
```

**Response (200):**
```json
{
  "success": true,
  "data": {
    "task_id": "task_1",
    "completion_status": "complete",
    "updated_at": "2024-01-15T10:30:00Z"
  }
}
```

### GET /api/v1/roadmaps/{roadmap_id}

Get a specific roadmap by ID.

**Response (200):**
```json
{
  "success": true,
  "data": { ... roadmap details ... }
}
```

## 10. Assessment Endpoints

### POST /api/v1/assessments

Record an assessment result.

**Request:**
```json
{
  "assessment_type": "coding_challenge",
  "skill_id": "javascript",
  "score": 85,
  "max_score": 100,
  "result": "pass"
}
```

**Response (201):**
```json
{
  "success": true,
  "data": {
    "assessment_id": "unique-id",
    "recorded_at": "2024-01-15T10:30:00Z"
  }
}
```

### GET /api/v1/assessments/history

Get the assessment history for the authenticated student.

**Response (200):**
```json
{
  "success": true,
  "data": [
    {
      "assessment_id": "unique-id",
      "skill_id": "javascript",
      "score": 85,
      "result": "pass",
      "taken_at": "2024-01-15T10:30:00Z"
    }
  ]
}
```

## 11. Progress Endpoints

### GET /api/v1/progress

Get the authenticated student's progress overview.

**Response (200):**
```json
{
  "success": true,
  "data": {
    "completed_tasks": 15,
    "total_tasks": 40,
    "completion_percentage": 37.5,
    "current_streak_days": 12,
    "longest_streak_days": 25,
    "recently_completed": [...],
    "upcoming_tasks": [...]
  }
}
```

### GET /api/v1/analytics/dashboard

Get dashboard analytics for the authenticated student.

**Response (200):**
```json
{
  "success": true,
  "data": {
    "career_readiness_score": 72,
    "skill_progress": {...},
    "roadmap_progress": {...},
    "weekly_progress": {...}
  }
}
```

## 12. AI Coach Endpoints

### POST /api/v1/ai-coach/chat

Chat with the AI career coach.

**Request:**
```json
{
  "message": "What skills do I need for a Full Stack Developer role?",
  "context": {
    "student_profile": { ... }
  }
}
```

**Response (200):**
```json
{
  "success": true,
  "data": {
    "response": "Based on your profile, you need...",
    "sources": [...],
    "confidence": 0.85
  }
}
```

**Errors:**
- 503: LLM not configured, using structured responses only

### GET /api/v1/ai-coach/status

Get AI coach configuration status.

**Response (200):**
```json
{
  "success": true,
  "data": {
    "llm_configured": true/false,
    "provider": "openai" | "anthropic" | "local" | null,
    "fallback_available": true
  }
}
```

## 13. AI Lab Endpoints

### POST /api/v1/ai-lab/search

Execute search algorithm demonstration.

**Request:**
```json
{
  "algorithm": "bfs" | "astar",
  "start_state": {...},
  "goal_state": {...}
}
```

**Response (200):**
```json
{
  "success": true,
  "data": {
    "algorithm": "bfs",
    "search_path": [...],
    "nodes_expanded": 15,
    "result": "goal_reached" | "goal_not_reached",
    "execution_time_ms": 45
  }
}
```

### POST /api/v1/ai-lab/plan

Execute state-space planning algorithm.

**Request:**
```json
{
  "initial_state": {...},
  "goal_state": {...},
  "available_actions": [...]
}
```

**Response (200):**
```json
{
  "success": true,
  "data": {
    "action_sequence": [...],
    "plan_valid": true,
    "nodes_expanded": 20,
    "execution_time_ms": 120
  }
}
```

### POST /api/v1/ai-lab/inference

Execute rule-based inference engine.

**Request:**
```json
{
  "facts": [...],
  "rule_set": "career_guidance"
}
```

**Response (200):**
```json
{
  "success": true,
  "data": {
    "conclusions": [...],
    "activated_rules": [...],
    "explanation": "..."
  }
}
```

### POST /api/v1/ai-lab/bayesian

Execute Bayesian network reasoning.

**Request:**
```json
{
  "variables": {
    "skill_mastery_prior": 0.7,
    "assessment_performance": 0.85
  }
}
```

**Response (200):**
```json
{
  "success": true,
  "data": {
    "estimated_mastery": 0.78,
    "probability_path": [...],
    "explanation": "..."
  }
}
```

### POST /api/v1/ai-lab/classify

Execute ML career classification.

**Request:**
```json
{
  "features": {
    "programming_interests": true,
    "skill_level": "intermediate",
    "project_experience": 3
  }
}
```

**Response (200):**
```json
{
  "success": true,
  "data": {
    "predicted_career": "Full Stack Developer",
    "confidence": 0.72,
    "feature_importance": {...},
    "classification_report": {...}
  }
}
```

## 14. Knowledge Ingestion Endpoints (Admin Only)

### POST /api/v1/knowledge/ingest

Ingest knowledge documents for RAG pipeline (admin authorization required).

**Note:** Protected administrative endpoint. Do not expose to ordinary students.

**Request:** Multipart form data with document files and metadata.

**Response:** Ingestion status and metadata.

**Errors:**
- 401: Not authenticated
- 403: Insufficient permissions
- 400: Invalid file format, size limits exceeded

## 15. CORS Configuration

**Allowed Origins** (configured via environment variables):
- `http://localhost:5173` (frontend dev server)
- `http://localhost:3000` (alternative frontend)
- Production origins determined at deployment

**Methods:** GET, POST, PUT, DELETE, PATCH, OPTIONS

**Headers:** Content-Type, Authorization, Accept

**Credentials:** true (for cookie-based auth) or as needed for JWT

## 16. Rate Limiting

**Sensitive/expensive endpoints** rate-limited:

- `POST /api/v1/recommendations`: 20 requests per minute per user
- `POST /api/v1/ai-lab/*`: 10 requests per minute per user
- `POST /api/v1/auth/*`: 5 requests per minute (brute force protection)
- `GET /api/v1/careers`: 60 requests per minute (public endpoint)

**Rate limit headers** included in responses:
- `X-RateLimit-Limit`
- `X-RateLimit-Remaining`
- `X-RateLimit-Reset`

## 17. OpenAPI/Swagger Documentation

All endpoints documented using FastAPI's built-in OpenAPI generation.
- Swagger UI available at `/docs`
- Reachable at `/redoc` for alternative format
- Generated automatically from Pydantic models and route decorators
---

## 18. Phase 3 Addendum (as-built)

Phase 3 enhanced §§7–11 without removing any endpoint. Authoritative detail:
`CAREER_RECOMMENDATION_DESIGN.md`, `SKILL_GAP_ANALYSIS_DESIGN.md`,
`ROADMAP_GENERATION_DESIGN.md`, `ASSESSMENT_ENGINE_DESIGN.md`.

### POST /api/v1/recommendations[/generate] (enhanced)
Optional `weights: {"skill":0.7,"preference":0.15,"evidence":0.15}` in body.
Each recommendation now includes `compatibility_score`, `skill_score`,
`score_breakdown`, `weights`, `met_skills`, `partial_skills`,
`top_priority_gaps`, `explanation_factors` (`match_score` = compatibility).
Algorithm version `structured-engine-v2`.

### GET /api/v1/recommendations/{career_id}/compatibility (new)
Single-career compatibility analysis for the caller (404 unknown career).

### POST /api/v1/skill-gaps/analyze (enhanced)
Gaps include `gap_levels`, `severity`, `priority_score`, `weight`,
`downstream_count`, `is_met`, `prerequisite_status`, `learning_task_id`;
summary adds `priority_gaps` and `weighted_gap`.

### Roadmaps (enhanced)
Generate/current/get responses add `phases`, `milestones`,
`already_mastered_tasks`, `career_id`, `weighted_completion_percentage`,
`next_task_ids`, `resume_task_ids`, `sequence_valid`, `warnings`. Tasks are
personalized (mastered skills skipped) and gain `phase_number`, `task_kind`,
`learning_objectives`, `practical_assignment`, `completion_criteria`.
Task PATCH also writes a progress record and returns `progress_id`.

### Progress (enhanced)
`POST /api/v1/progress` validates `completion_status` enum and syncs the
caller's roadmap task (`data.roadmap_sync`). `GET /api/v1/progress` summary
adds roadmap completion, next/resume tasks, milestones and
`skill_proficiency`; top-level `roadmap_progress` added.

### Assessments (enhanced)
`GET /api/v1/assessments/questions?skill_id=` (new) — answer-free questions.
`POST /api/v1/assessments/submit` (new) — `{skill_id, answers[{question_id,
selected_index}], update_profile?}` → server-scored `{score, max_score,
percentage, result, passed, suggested_proficiency, profile_updated,
recommendation, career_recommendations}`. Manual `POST /api/v1/assessments`
unchanged. `correct_index` is never present in any response.

---

## 19. Phase 4 Addendum (as-built)

Auth hardening, assessment v2, weekly scheduling, analytics, evidence aliases.
See `AUTHENTICATION_SECURITY.md`, `ASSESSMENT_ENGINE_DESIGN.md` (Phase 4
additions), `ROADMAP_SCHEDULING.md`, `ANALYTICS_API.md`.

- **Tokens:** access tokens now default to 15 min
  (`ACCESS_TOKEN_EXPIRE_MINUTES`); login/register also return
  `refresh_token` + `refresh_expires_in` (days, default 7).
  `POST /api/v1/auth/refresh` rotates single-use refresh tokens
  (SHA-256 at rest; reuse revokes all sessions). Logout revokes both.
  Rate limits added (env-configured, in-memory): auth 10/min (IP+email),
  refresh 20/min, assessment submit/adaptive 20/min/user, recommendations +
  roadmap generate 20/min/user → `429 ERR_RATE_LIMITED` + `Retry-After`.
- **Assessments:** questions carry `topic`;
  `GET /questions?skill_id=&count=&shuffle=&seed=` (balanced selection);
  `POST /api/v1/assessments/adaptive` (stateless next-question);
  submit responses add `observed_score`, `estimated_mastery`,
  `confirmed_proficiency`.
- **Roadmaps:** responses include `schedule` (weekly allocation);
  `POST /api/v1/roadmaps/{roadmap_id}/schedule` `{available_hours_per_week?}`
  reschedules without changing tasks (0 → 422).
- **Analytics (new):** `GET /api/v1/analytics/{dashboard,skills,learning,assessments,roadmap}`
  — owner-scoped, computed from real records, `insufficient_data` flags.
- **Recommendations:** evidence matching gains documented aliases
  (`js→javascript`, `reactjs→react`, `mongo→mongodb`, …) with
  `score_breakdown.evidence.matched_details` traceability. Scoring formulas unchanged.
