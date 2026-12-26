# CareerPilot AI

AI-based intelligent career guidance and planning system. Students register,
maintain a profile with skills and proficiency, explore career pathways
(Full Stack Developer, Data Analyst, AI/ML Engineer), analyze skill gaps, and
generate personalized learning roadmaps.

## Final Submission (Phase 9)

Complete academic submission in `docs/final_submission/`: final project report
(Markdown + DOCX + PDF, 14 chapters), 10 Mermaid architecture diagrams, real
application screenshots, requirements & FAI traceability matrices, 16-slide
presentation (PPTX with speaker notes), live demo script, and viva Q&A.
Evidence inventory: `docs/PHASE_9_EVIDENCE_INVENTORY.md`. Nothing is claimed
deployed; known limitations are listed in the report's Chapter 13.

## Phase 8: Production Readiness & Deployment Hardening (previous milestone)

Deployment package complete and verified locally (**not deployed** — no provider configured):
Dockerfiles + compose (Chroma volume), CI workflow, liveness/readiness endpoints,
production smoke suite (18/18 PASS), pinned **Python 3.12** runtime (clean-venv
install verified; 3.15 cannot install chromadb deps), security review.
See `docs/PRODUCTION_DEPLOYMENT_GUIDE.md` and `docs/PHASE_8_COMPLETION_REPORT.md`.

```powershell
cd backend; python -m app.database.seed; python -m app.ai_engine.rag.ingest
python scripts/smoke_test.py     # BASE_URL env, 18 checks
python scripts/verify_llm.py     # honest LLM status (UNVERIFIED without a key)
```

## Phase 7: AI Intelligence Completion (RAG, LangChain, FAI Modules) (previous milestone)

- **Real RAG pipeline**: curated docs + seed knowledge ingested into persistent
  Chroma (29 docs / 209 chunks), TF-IDF embeddings, grounded Coach chat with
  genuine source references and honest insufficient-evidence abstention
- **Module IV Minimax**: real Tic-Tac-Toe minimax + alpha-beta (was placeholder)
- **Module V Inference**: new `POST /api/v1/ai-lab/inference` (forward chaining)
- **Module VI Knowledge**: implemented knowledge base + query endpoints
- **Module VIII**: full CPT (good/partial/poor); **IX** classifier limits labelled
- Verified: backend **117 passed** (real Atlas), frontend 11 unit + **13 Playwright**

```powershell
cd backend
python -m app.ai_engine.rag.ingest   # (re)build the persistent vector index
```

## Phase 6: E2E Testing, HttpOnly Cookie Auth & Hardening (previous milestone)

- Refresh tokens now live **only** in an HttpOnly, path-scoped cookie
  (rotation + reuse detection + CSRF header/Origin checks) — JS never sees them
- **Playwright E2E: 13 passed** (auth, full student journey, responsive
  390/768/1440, axe accessibility) + backend **98 passed** incl. real Atlas
- Route-level code splitting: initial JS 962 kB → 412 kB (gzip 281→127 kB)
- CI workflow (`.github/workflows/ci.yml`), deployment guide, Phase 6 docs

```powershell
cd frontend
npm run test:e2e        # starts backend + frontend, runs Chromium suites
npm test                # Vitest (11)
npm run build           # production build
```

## Phase 5: Complete React Frontend (previous milestone)

Full React + TypeScript + Vite + Tailwind application in `frontend/`, connected
to every backend API above (see `docs/FRONTEND_ARCHITECTURE.md`):

```powershell
cd frontend
npm install
Copy-Item .env.example .env.local   # VITE_API_BASE_URL=http://localhost:8000
npm run dev                          # http://localhost:5173
npm test                             # 11 Vitest tests (mocked API)
npm run test:e2e                     # Playwright (needs backend/.env MongoDB)
npm run build                        # production build (verified)
```

Pages: Login/Register, Onboarding + Profile, Dashboard, Career Discovery,
AI Recommendations, Skill Gap Analysis, Learning Roadmap (+weekly schedule),
Placement Preparation (assessments), Progress Analytics (Recharts),
AI Career Coach, AI Lab (9 FAI modules, live backend execution),
Settings — in the approved Fresh Career Growth sidebar design.
Auth: short-lived access token in memory + rotating refresh token in
sessionStorage with single-flight refresh (security notes in
`docs/FRONTEND_API_INTEGRATION.md`).

## Phase 4: Hardening, Real MongoDB, Scheduling & Analytics (previous milestone)

- **Real MongoDB verified on Atlas**: ping/seed/indexes/health + 6 real integration tests pass; app DB seeded (see `docs/REAL_MONGODB_VERIFICATION.md`)
- **Auth hardening**: 15-min access tokens, rotating refresh tokens (SHA-256 at rest, reuse detection), in-memory rate limiting
- **Assessments v2**: topics, configurable balanced selection, seeded shuffle, stateless adaptive mode, observed/estimated/confirmed distinction
- **Weekly scheduling**: dependency-aware capacity allocation + rescheduling endpoint
- **Analytics APIs**: dashboard/skills/learning/assessments/roadmap from real records
- **Evidence aliases**: traceable alias matching (`js→javascript`, …), no fuzzy guessing
- **Data model**: embedded roadmap tasks confirmed canonical (`roadmap_tasks` deprecated)

## Phase 3: Career Intelligence (previous milestone)

Transparent, data-driven career guidance on top of the Phase 2 platform —
no hardcoded scores, no invented requirements or URLs.

- **Recommendations**: requirement-relative skill scores + composite
  compatibility (skill 0.70 / preference 0.15 / evidence 0.15, configurable),
  ranked with full score breakdowns and explanations;
  `GET /api/v1/recommendations/{career_id}/compatibility`
- **Skill gaps**: per-skill gap levels/severity, priority scores factoring
  weight + prerequisites + downstream dependents, real learning tasks
- **Roadmaps**: personalized to current proficiency (mastered tasks skipped),
  dependency-aware topological sequencing with parallel phases, milestones,
  objectives, assignments and completion criteria
- **Progress**: synced with roadmap tasks in both directions, resume/next-task
  views, milestone status, count- and hours-weighted completion
- **Assessments**: 54-question server-side MCQ bank, answers never exposed
  before submission, server scoring, opt-in proficiency updates
- Phase 2 preserved: JWT auth, profiles, seed data, ownership, error envelopes

- **Note:** no MongoDB server was available in the Phase 2/3 environment, so
  real-database integration tests are opt-in and currently skipped
  (76 passed, 5 skipped). See `docs/PHASE_3_TEST_REPORT.md`.

## Quick start

### Backend

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env   # then set MONGODB_URI and a strong JWT_SECRET
python -m app.database.seed           # needs a reachable MongoDB
python -m uvicorn app.main:app --reload --port 8000
```

- API docs: http://localhost:8000/docs
- Health (real MongoDB ping): http://localhost:8000/api/v1/health

Without MongoDB the app still starts in degraded mode and database endpoints
return `503 ERR_DATABASE_UNAVAILABLE` — it never fabricates a connection.

### Tests

```powershell
cd backend
python -m pytest tests -q             # 97 passed with real MongoDB (91 mocked + 6 real); 91 passed/6 skipped without
$env:RUN_MONGODB_INTEGRATION_TESTS="1"  # + reachable MONGODB_URI
python -m pytest tests/test_real_mongodb_integration.py -v
```

### Frontend

The frontend was initialized in Phase 5 (previously empty directories).
All Phase 3 API additions are backward-compatible; see
`docs/API_SPECIFICATION.md` (addendum) and each endpoint's Swagger schema.

## Layout

```
backend/
  app/
    main.py            FastAPI app, lifespan, health, error envelopes, logging
    core/              config.py, security.py (bcrypt/JWT), dependencies.py (get_current_user)
    database/          connection.py, schemas.py (indexes), seed_data.py, seed.py
    schemas/           auth.py, profile.py, career.py, common.py
    services/          profile_service.py, roadmap_service.py, assessment_service.py
    api/v1/            auth, profile, users (legacy), careers, skills,
                       recommendations, skill_gaps, roadmaps, assessments,
                       progress, ai_coach, ai_lab
    ai_engine/         recommendations/ (scoring + engine), assessments/ (question bank),
                       agent and other existing AI modules (preserved)
  tests/               unit/mocked tests + opt-in real-MongoDB integration tests
  .env.example
docs/                  design & report documents (below)
```

## Documentation

| Document | Contents |
|----------|----------|
| `docs/PHASE_6_COMPLETION_REPORT.md` · `PLAYWRIGHT_TEST_REPORT.md` · `PERFORMANCE_REPORT.md` | Phase 6 results, E2E evidence, bundle measurements |
| `docs/AUTHENTICATION_COOKIE_MIGRATION.md` · `DEPLOYMENT_HARDENING.md` · `E2E_TEST_STRATEGY.md` | Cookie auth design, deployment, test strategy |
| `docs/PHASE_4_ASSESSMENT.md` · `PHASE_4_IMPLEMENTATION.md` · `PHASE_4_TEST_REPORT.md` | Phase 4 audit, implementation, results |
| `docs/REAL_MONGODB_VERIFICATION.md` · `AUTHENTICATION_SECURITY.md` | Real Atlas verification; refresh/rotation/rate-limit design |
| `docs/ROADMAP_SCHEDULING.md` · `ANALYTICS_API.md` · `ROADMAP_DATA_MODEL.md` | Scheduling, analytics endpoints, task-storage decision |
| `docs/PHASE_3_ASSESSMENT.md` | Phase 3 audit, implementation status, API/DB changes, limitations |
| `docs/CAREER_RECOMMENDATION_DESIGN.md` | Scoring formulas, composite weights, ranking, worked example |
| `docs/SKILL_GAP_ANALYSIS_DESIGN.md` | Gap/priority algorithm, prerequisites, worked example |
| `docs/ROADMAP_GENERATION_DESIGN.md` | Personalization, sequencing/phases, milestones, progress sync |
| `docs/ASSESSMENT_ENGINE_DESIGN.md` | Question bank, answer secrecy, scoring, proficiency mapping |
| `docs/PHASE_3_TEST_REPORT.md` | Phase 3 test results, regression, skipped real-DB tests |
| `docs/PHASE_2_ASSESSMENT.md` | Phase 2 inspection findings, MongoDB verification, blockers |
| `docs/AUTHENTICATION_DESIGN.md` | Password hashing, JWT design, revocation, error/log policy |
| `docs/STUDENT_PROFILE_DESIGN.md` | Profile model, endpoints, update/completion semantics, ownership |
| `docs/DATABASE_SCHEMA.md` | As-built collections, fields, 28 indexes, seed behavior |
| `docs/PHASE_2_TEST_REPORT.md` | Phase 2 test layers, results, smoke tests, unverified items |
| `docs/API_SPECIFICATION.md` | Original API contract |
| `docs/DATABASE_DESIGN.md` | Original database design (see DATABASE_SCHEMA.md for as-built truth) |

## Configuration

All settings come from the environment / `backend/.env` (see `.env.example`):
`MONGODB_URI`, `DATABASE_NAME`, `MONGODB_SERVER_SELECTION_TIMEOUT_MS`,
`JWT_SECRET` (**required in production** — empty means an ephemeral secret and
tokens die on restart), `JWT_ALGORITHM`, `ACCESS_TOKEN_EXPIRE_MINUTES` (15), `REFRESH_TOKEN_EXPIRE_DAYS` (7), `RATE_LIMIT_*_PER_MINUTE`, `MONGODB_TEST_URI`/`MONGODB_TEST_DATABASE_NAME` (tests), `CORS_ORIGINS`, `LOG_LEVEL`.
