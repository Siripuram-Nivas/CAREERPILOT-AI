# Requirements Traceability Matrix

Status key: I implemented · U unit · M mocked-API · R real-MongoDB · B browser E2E · L live-verified · D deployed (none).

| ID | Requirement | Module / source file | API endpoint | Test evidence | Status | Limitation |
|----|-------------|---------------------|--------------|---------------|--------|-----------|
| FR-1 | Registration/login/logout, duplicate rejection | `api/v1/auth.py`, `core/security.py` | `/auth/register|login|logout|me|refresh` | test_auth, test_phase4_auth, real flow, Playwright auth | I,U,M,R,B,L | No password reset |
| FR-2 | Profile CRUD + completion | `services/profile_service.py`, `schemas/profile.py` | `/profile`, `/profile/completion` | test_profile, journey E2E | I,U,M,R,B,L | — |
| FR-3 | Career discovery | `api/v1/careers.py`, `skills.py` | `/careers`, `/careers/{id}`, `/skills` | test_careers_seed, E2E search/details | I,U,M,R,B,L | 3 demo careers |
| FR-4 | Ranked explainable recommendations | `ai_engine/recommendations/scoring.py` | `/recommendations`, `/history`, `/{id}/compatibility` | test_phase3_scoring/api, E2E | I,U,M,R,B,L | Education unscored by design |
| FR-5 | Skill-gap analysis | scoring.identify_skill_gaps | `/skill-gaps/analyze` | phase3 tests + E2E | I,U,M,R,B,L | Direct downstream only |
| FR-6 | Personalized roadmap + schedule | `services/roadmap_service.py`, `scheduling_service.py` | `/roadmaps/generate|current|{id}`, `/tasks/{id}`, `/{id}/schedule` | phase3/4 tests, E2E toggle, real flow | I,U,M,R,B,L | Estimates only |
| FR-7 | Assessments (secret answers, server scoring) | `ai_engine/assessments/question_bank.py`, `services/assessment_service.py` | `/assessments/questions|adaptive|submit|history` | phase3/4 tests, E2E, real submit | I,U,M,R,B,L | 3 Q/skill indicative |
| FR-8 | Progress analytics | `services/analytics_service.py` | `/analytics/*` (5) | phase4 tests, E2E | I,U,M,B,L | Python-side aggregation |
| FR-9 | AI Coach grounded chat | `ai_engine/rag/*`, `api/v1/ai_coach.py` | `/ai-coach/chat`, `/rag/status`, `/ingest` | test_phase7, E2E coach step | I,U,M,L (LLM unverified) | Extractive w/o key |
| FR-10 | AI Lab demonstrations | `ai_engine/**` (9 modules) | `/ai-lab/*` (9) | unit+API per module, E2E BFS | I,U,M,L | Minimax=TTT scope; IX predict=rule-based |
| NFR-1 | Security (cookies/CSRF/CORS/rate limit/ownership) | `core/{security,dependencies,rate_limit}.py`, `main.py` | all | auth suites, Playwright cookie assertions, smoke | I,U,M,R,B,L | In-memory limiter single-process |
| NFR-2 | Reliability (health, degraded mode) | `main.py` health endpoints | `/health`, `/health/live`, `/health/ready` | test_phase8_ops, smoke | I,U,M,L | No external monitoring wired |
| NFR-3 | Reproducible install | `requirements.txt`, `package-lock.json` | — | clean 3.12 venv install verified | I,L | 3.15 unsupported for full stack |
| NFR-4 | Deployment artifacts | `backend/Dockerfile`, `frontend/Dockerfile`, `docker-compose.yml`, CI | — | artifacts reviewed; **Docker build not executed (no Docker here)** | I (unverified build) | No live deployment |
