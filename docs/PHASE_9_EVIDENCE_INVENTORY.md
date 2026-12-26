# Phase 9 Evidence Inventory

Status legend: **I** implemented · **U** unit-tested (pure logic) · **M** mocked-API tested · **R** real-MongoDB integration tested · **B** browser (Playwright) tested · **L** locally verified live · **D** deployed & independently verified (**nothing in this project is D** — no public deployment exists).

| Feature | Source files | API | DB | Algorithm | Tests | Status | Limitation |
|---------|-------------|-----|----|-----------|-------|--------|-----------|
| Registration/login/logout/me | `api/v1/auth.py`, `core/security.py`, `core/dependencies.py`, `services/refresh_token_service.py` | `/auth/*` (5) | users, student_profiles, refresh_tokens | bcrypt-12, JWT + ver, rotation/reuse | test_auth, test_phase4_auth, real-DB flow, Playwright auth | I,U,M,R,B,L | No password reset/email verify |
| Refresh cookie + CSRF | `auth.py` (_check_cookie_request), config cookie vars | `/auth/refresh`, `/logout` | refresh_tokens | SHA-256 at rest, single-use rotation | phase4_auth (cookie), Playwright rotation | I,U,M,R,B,L | Custom-header CSRF (not token) |
| Profile + completion | `services/profile_service.py`, `schemas/profile.py`, `api/v1/profile.py` (+legacy users) | `/profile`, `/profile/completion` | student_profiles | 12-field completion | test_profile, journey E2E | I,U,M,R,B,L | — |
| Careers/skills | `api/v1/careers.py`, `skills.py`, `database/seed_data.py` | `/careers`, `/skills` | careers, skills | Seed knowledge base (demonstration-labelled) | test_careers_seed, real seed, E2E discovery | I,U,M,R,B,L | 3 careers/18 skills demo data |
| Recommendations | `ai_engine/recommendations/scoring.py`, `api/v1/recommendations.py` | `/recommendations`, `/generate`, `/history`, `/{id}/compatibility` | recommendation_history | Weighted skill score + composite (0.70/0.15/0.15) | test_phase3_scoring/api, E2E, real flow | I,U,M,R,B,L | Education unscored (no validated mapping) |
| Skill gaps | scoring.identify_skill_gaps, `api/v1/skill_gaps.py` | `/skill-gaps/analyze` | (reads profile+careers) | gap_levels, priority_score w/ downstream | phase3 tests, E2E | I,U,M,R,B,L | Direct downstream only |
| Roadmap + schedule | `services/roadmap_service.py`, `scheduling_service.py`, `api/v1/roadmaps.py` | `/roadmaps/*` (5) | roadmaps (embedded tasks) | Kahn topo, phases, weekly greedy allocation | phase3/4 tests, E2E toggle, real flow | I,U,M,R,B,L | Estimates, not guarantees |
| Progress sync | `api/v1/progress.py` | `/progress` | progress | Latest-per-task status | ownership/phase4 tests, E2E | I,U,M,R,B,L | Append-only log semantics |
| Assessments | `ai_engine/assessments/question_bank.py` (54 MCQ), `services/assessment_service.py` | `/assessments/questions|adaptive|submit|history` | assessments | Server scoring, difficulty-balanced/adaptive selection | phase3/4 tests, E2E secrecy | I,U,M,R,B,L | 3 questions/skill — indicative only |
| Analytics | `services/analytics_service.py`, `api/v1/analytics.py` | `/analytics/*` (5) | all above (read) | Owner-scoped aggregations, insufficient-data flags | phase4 tests, E2E | I,U,M,B,L | Python-side aggregation at this scale |
| AI Coach (agent) | `ai_engine/agent.py` | `/ai-coach/analyze`, `/skill-gaps` | — (stateless profile input) | Agent + deterministic scoring | agent test, E2E coach step | I,U,M,B,L | No chat persistence |
| AI Coach (RAG chat) | `ai_engine/rag/*`, `api/v1/ai_coach.py` | `/ai-coach/chat`, `/rag/status`, `/ingest` | Chroma (209 chunks) | TF-IDF retrieval + extractive/OpenAI generation | test_phase7 (ingest/retrieve/injection/ownership) | I,U,M,L | Real LLM unverified (no key); TF-IDF lexical |
| Module II BFS | `ai_engine/search/bfs.py` | `/ai-lab/bfs` | — | Queue BFS, path reconstruction | unit + API + E2E | I,U,M,B,L | Graph supplied by user |
| Module III A* | `ai_engine/search/astar.py` | `/ai-lab/astar` | — | f=g+h, priority queue | unit + API | I,U,M,L | Heuristic supplied by user |
| Module IV Minimax | `games/minimax_demo.py` | `/ai-lab/minimax` | — | Tic-Tac-Toe minimax + alpha-beta | unit + API (win/block/terminal/invalid) | I,U,M,L | Tic-Tac-Toe scope only |
| Module V Inference | `reasoning/inference_engine.py` | `/ai-lab/inference` | — | Forward chaining, 3 rules | unit + API (activate/no-match) | I,U,M,L | Fixed small rule set |
| Module VI Knowledge | `knowledge/knowledge_base.py` | `/ai-lab/knowledge*` | seed records in-memory | Structured records + relationships | API tests | I,U,M,L | Not a graph DB/ontology |
| Module VII Planner | `planning/state_planner.py` | `/ai-lab/plan` | — | STRIPS BFS over actions | API live (reachable/unreachable) | I,U,M,L | Fixed Interview-Ready problem |
| Module VIII Bayesian | `uncertainty/bayesian_network.py` | `/ai-lab/bayesian` | — | Bayes + CPT (good/partial/poor) | unit (hand-checked posteriors) + API | I,U,M,L | Educational CPT, not measurement |
| Module IX ML | `learning/career_classifier.py` | `/ai-lab/classifier/*` | — (in-memory train) | DecisionTree on 3-row synthetic; predict = rule-based | API train/predict tests | I,U,M,L | Predict does **not** use the tree; confidence hardcoded 0.7; no real-world accuracy |
| Health/ops | `main.py`, `database/connection.py` | `/health`, `/health/live`, `/health/ready` | Mongo ping | Real awaited ping; degraded mode | phase4/8 tests, smoke 18/18 | I,U,M,R,L | No aggregator integration |

Re-run evidence (2026-12-27): backend mocked **111 passed / 7 skipped**, with real MongoDB **117 passed / 1 skipped** (LLM test); frontend Vitest **11 passed**; Playwright **13 passed** (Phase 8 run, same code paths); production build OK; smoke **18/18**.
