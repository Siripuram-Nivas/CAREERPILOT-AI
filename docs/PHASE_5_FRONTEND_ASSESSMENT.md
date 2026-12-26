# Phase 5 Frontend Assessment (pre-implementation audit)

## 1. Existing frontend

`frontend/` contained only empty directories (`src/{components,context,hooks,
pages,services}`) — **no package.json, no source files, no build tooling**.
This phase therefore initializes the frontend from scratch in the existing
folder structure, per instructions. Node v26 / npm 11 are available.

## 2. Backend contracts verified (source of truth)

Inspected OpenAPI (`app.openapi()`, 40 paths), route modules, Pydantic schemas,
and exercised AI-Lab/AI-Coach endpoints live via TestClient. CORS allows
`localhost:5173`/`3000` with `Authorization` + `X-Request-ID`.

| Area | Endpoints (auth) | Envelope/notes |
|------|------------------|----------------|
| Auth | `POST /auth/register` (201), `/login`, `/refresh`, `GET /auth/me`, `POST /auth/logout` (JWT bearer) | `{success,data}`; register/login/refresh `data` = `{access_token, token_type, expires_in(min)=15, refresh_token, refresh_expires_in(days)=7, user}` (+`profile_created` on register). Errors `{success:false,error:{code,message,details?}}` (401/403/409/422/429) |
| Profile | `GET/PUT/PATCH /profile`, `GET /profile/completion` (all JWT) | Profile fields per `schemas/profile.py`; completion = 12 fields |
| Careers/Skills | `GET /careers`, `GET /careers/{id}` (public), `GET /skills` (public) | `CareerSummary{career_id,title,description,required_skill_count,…}`, `CareerDetail{required_skills[],learning_tasks[],suggested_projects,…}` |
| Recommendations | `POST /recommendations[/generate]` (body optional: `target_careers?/target_preferences?/available_hours_per_week?/weights?`), `GET /history`, `GET /{career_id}/compatibility` (JWT) | Ranked `{compatibility_score=match_score, skill_score, score_breakdown{skill,preference,evidence{matched_details[]}}, matched/met/partial/missing_skills, top_priority_gaps, explanation_factors}`; algorithm `structured-engine-v2` |
| Skill gaps | `POST /skill-gaps/analyze {target_career_id}` (JWT), `GET /skill-gaps/` public skill list | Gaps: `current/required_proficiency, gap_levels, severity, priority_score, weight, downstream_count, prerequisite_status, learning_task_id` |
| Roadmaps | `POST /roadmaps/generate {target_career_id, available_hours_per_week?}`, `GET /current`, `GET /{id}`, `PATCH /tasks/{task_id}`, `POST /{id}/schedule` (JWT) | Tasks: `phase_number, prerequisite_task_ids, satisfied_prerequisite_task_ids, task_kind, learning_objectives, completion_criteria, estimated_hours/weeks, completion_status`; plus `phases[]`, `milestones[]`, `already_mastered_tasks[]`, `schedule{weeks[]}`, completion %s, `next_task_ids` |
| Progress | `POST /progress`, `GET /progress`, `GET /progress/{id}` (JWT) | POST returns record + `roadmap_sync`; GET adds summary + `roadmap_progress` |
| Assessments | `GET /assessments/questions?skill_id=&count=&shuffle=&seed=`, `POST /assessments/adaptive`, `POST /assessments/submit {skill_id, answers[], update_profile?}`, `POST /assessments` (manual), `GET /`, `/history`, `/{id}` (JWT) | Questions never contain answers. Submit → `{score,max_score,percentage,result,passed,suggested_proficiency,observed_score,estimated_mastery,confirmed_proficiency,profile_updated,answers,career_recommendations}` |
| Analytics | `GET /analytics/{dashboard,skills,learning,assessments,roadmap}` (JWT) | Shapes per `docs/ANALYTICS_API.md`, incl. `insufficient_data` flags |
| AI Coach | `POST /ai-coach/analyze {student_profile, target_career_id?}` (no auth), `POST /ai-coach/skill-gaps {message, profile}` | Analyze → agent result with `recommendations[]` (real scores since Phase 3 fix). **No /chat or /status endpoint exists** (API_SPEC §12 is aspirational) — chat UI must compose these two endpoints and must not claim RAG: `sources` is always `[]` |
| AI Lab | `POST /ai-lab/{bfs,astar,minimax,bayesian,classifier/predict,classifier/train,plan}` (no auth) | BFS `{path,search_order,nodes_expanded,goal_reached,path_length}`; A* `{path,total_cost,explored_order,…}`; Bayesian `{prior_probability,posterior_probability,probability_distribution,estimated_mastery,explanation}`; Minimax returns placeholder (`best_move:null` — UI must say so honestly); Classifier (fixed Phase 5 wiring) `{predicted_career,confidence,feature_importance}`; Plan (fixed Phase 5 wiring) `{action_sequence,available_actions,goal_reached,…}` for the Interview-Ready problem. **No inference-engine or knowledge endpoint exists** — Modules V/VI in UI use careers/skills APIs (VI) and an explicit "not exposed by API" state (V) |

## 3. Backend defects found & fixed during audit (wiring only)

1. `POST /ai-lab/plan` → 500 (`problem_name` kwarg; planner set/dict bugs,
   ignored initial facts, unorderable enum sort). Fixed endpoint mapping +
   planner correctness; verified reachable + unreachable plans.
2. `POST /ai-lab/classifier/predict` → 500 (dataclass vs `Dict` response
   model). Fixed with `asdict`.
No scoring/algorithm semantics changed; backend suite still passes.

## 4. Token-storage decision (documented implication)

Backend returns the refresh token in the **response body** (not HttpOnly
cookie). Per instructions the backend contract is not changed in this phase.
Frontend mitigation: access token in **memory only**; refresh token in
`sessionStorage` (tab-scoped, cleared on tab close/logout) rather than
`localStorage`; on reload a single-flight refresh exchange restores the
session; `401` → one refresh attempt → retry once → logout. Residual XSS
risk is documented in `FRONTEND_API_INTEGRATION.md`. A future backend
cookie-based contract would remove this tradeoff.

## 5. Missing screens → build list

Login, Register, Onboarding/Profile, Dashboard, Career Discovery (+detail),
Recommendations (+why explorer +history), Skill Gaps, Roadmap (+schedule),
Placement Preparation (assessment flow), Analytics, AI Coach, AI Lab
(9 modules, honest unavailable states), Settings — all behind ProtectedRoute
(except AI Lab/coach endpoints are public on the backend, but pages live
inside the authenticated shell per the approved navigation).

## 6. Plan

Vite + React + TS + Tailwind v4 (theme tokens from the approved palette),
React Router, TanStack Query, React Hook Form + Zod, Lucide, Recharts.
Central `apiClient` with refresh queue; services per domain; reusable UI
components; Vitest + Testing Library tests (mocked fetch); production build +
preview smoke test; optional Playwright skipped if browser download is
infeasible (documented).
