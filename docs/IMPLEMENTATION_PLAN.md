# CareerPilot AI - Implementation Plan

## Overview

This document outlines the phased implementation plan for the CareerPilot AI application, following the 18 phases specified in the project requirements.

## Phase 1 — Discovery and Planning

**Completed Activities:**
- [x] Inspect workspace (empty directory detected)
- [x] Review syllabus and requirements (from FAI Lab Reports and project prompt)
- [x] Create SRS.md
- [x] Create design specification (UI_UX_DESIGN_SPECIFICATION.md)
- [x] Create architecture (SYSTEM_ARCHITECTURE.md)
- [x] Design database schemas (DATABASE_DESIGN.md)
- [x] Define API contracts (API_SPECIFICATION.md)
- [x] Map AI modules to application features (AI_MODULE_MAPPING.md)
- [x] Create RAG design (RAG_DESIGN.md)
- [x] Create testing strategy (TESTING_STRATEGY.md)
- [x] Create implementation plan (IMPLEMENTATION_PLAN.md)

**Phase 1 Deliverables:**
- All planning documents created and verified
- Workspace directory structure established
- Dependencies research begun

**Remaining Blockers from Phase 1:**
- None (all planning documents complete)

---

## Phase 2 — Project Foundation

**Activities:**
- [ ] Initialize frontend with Vite + React + Tailwind
- [ ] Initialize backend with FastAPI + Python
- [ ] Configure MongoDB connection
- [ ] Add environment settings (.env.example files)
- [ ] Create authentication system (JWT, bcrypt, protected routes)
- [ ] Add logging and error handling middleware
- [ ] Set up CORS configuration
- [ ] Create base project structure

**Phase 2 Deliverables:**
- Working FastAPI backend that starts on localhost:8000
- Working React frontend that starts on localhost:5173
- MongoDB connection configured and testable
- Environment variables configured (.env.example)
- Authentication functional (register, login, me endpoint)
- Logging middleware operational (redacts secrets)
- CORS configured for frontend origin

**Remaining Blockers from Phase 2:**
- MongoDB setup may require local installation or Atlas account
- Node.js/npm required for frontend initialization

---

## Phase 3 — Core Application

**Activities:**
- [ ] Student profiles (CRUD operations in MongoDB)
- [ ] Career knowledge base (seed data, retrieval endpoints)
- [ ] Career discovery (GET /api/v1/careers)
- [ ] Dashboard (integrated with backend data)
- [ ] Progress tracking (progress collection, progress endpoint)
- [ ] Seed data (careers, skills, sample students)

**Phase 3 Deliverables:**
- Student profile create, read, update operations
- Three career paths seeded: Full Stack Developer, Data Analyst, AI/ML Engineer
- Career discovery endpoint returns seeded career data
- Dashboard displays real data (not hardcoded) from database
- Progress tracking basic structure
- Seed scripts run and data persists in MongoDB

**Remaining Blockers from Phase 3:**
- Seed data must be idempotent and labeled as synthetic
- Profile data must connect to recommendation engine

---

## Phase 4 — AI Engine

**Activities (test each algorithm independently):**
- [ ] Module I — Career Coach Agent (agent.py)
- [ ] Module II — BFS on learning graph (bfs.py)
- [ ] Module III — A* on roadmap graph (astar.py)
- [ ] Module IV — Minimax game demonstration (minimax_demo.py)
- [ ] Module V — Inference engine (inference_engine.py)
- [ ] Module VI — Knowledge base and reasoning (knowledge_base.py)
- [ ] Module VII — State-space planner (state_planner.py)
- [ ] Module VIII — Bayesian network (bayesian_network.py)
- [ ] Module IX — ML career classifier (career_classifier.py)

**Phase 4 Deliverables:**
- All 9 AI modules implemented as independent, testable Python modules
- Each module has test function demonstrable with input/output
- Modules share central knowledge base in MongoDB
- AI lab API endpoints expose all 9 modules
- Unit tests pass for each module

**Remaining Blockers from Phase 4:**
- Bayesian network CPT validation
- ML classifier with synthetic labeled data
- Planning algorithm precondition verification

---

## Phase 5 — RAG and LangChain

**Activities:**
- [ ] Prepare knowledge documents (seed 10+ career/skill documents)
- [ ] Implement ingestion pipeline (document -> chunk -> embed)
- [ ] Build embeddings (configurable provider, local fallback)
- [ ] Store vectors in Chroma persistent storage
- [ ] Implement retrieval (similarity search, metadata filtering)
- [ ] Implement LangChain orchestration (RetrievalQA chain)
- [ ] Add grounded explanations and source metadata
- [ ] Add provider configuration and fallback handling

**Phase 5 Deliverables:**
- Knowledge documents ingested into Chroma vector store
- Embeddings generated and persist across runs
- Relevant documents retrieved for example queries
- RAG query endpoint functional (with and without LLM API key)
- Source citations included in RAG responses
- Fallback behavior when no LLM configured (show retrieved docs, no fake LLM output)

**Remaining Blockers from Phase 5:**
- Embedding provider configuration (HuggingFace local vs OpenAI API)
 Chroma persistence across application restarts

---

## Phase 6 — Frontend Integration

**Activities:**
- [ ] Connect all screens to actual API endpoints
- [ ] Add interactive AI visualizations (search algorithm demos)
- [ ] Add roadmap interactions (task completion, progress updates)
- [ ] Add explainability panels (recommendation explanations)
- [ ] Add responsive layouts (desktop, tablet, mobile)
- [ ] Implement all required UI states (initial, loading, success, empty, error, validation)

**Phase 6 Deliverables:**
- All 11 navigation items in fixed sidebar functional
- Every API-connected feature supports: initial, loading, success, empty, error, validation states
- Sidebar navigation works consistently across screen sizes
- Design tokens (colors, typography, spacing) consistent throughout
- No broken API connections (graceful degradation when data missing)

**Remaining Blockers from Phase 6:**
- Connecting all 11 pages to backend APIs
- Implementing responsive design for all screens

---

## Phase 7 — Testing and Validation

**Activities:**
- [ ] Run unit tests (backend and frontend)
- [ ] Run integration tests
- [ ] Run end-to-end tests (complete user journey)
- [ ] Check authorization (ownership checks)
- [ ] Verify recommendation calculations (structured engine, not hardcoded)
- [ ] Check RAG source grounding (citations match retrieved docs)
- [ ] Validate logs do not expose secrets
- [ ] Fix all critical bugs

**Phase 7 Deliverables:**
- All backend pytest tests pass (critical path)
- All frontend React Testing Library tests pass
- E2E test journey completes successfully
- Authorization verified (users can only access their own data)
- Recommendation scores calculated by algorithm, not hardcoded
- RAG source citations verified against actual retrieved documents
- No secrets in logs (verified by inspection)
- All critical bugs fixed or documented as known limitations

**Remaining Blockers from Phase 7:**
- Any test failures that prevent delivery
- Authorization bypasses discovered

---

## Phase 8 — Documentation and Delivery

**Activities:**
- [ ] Complete source code (all phases implemented)
- [ ] SRS documentation
- [ ] Architecture documentation
- [ ] Design specification
- [ ] Database documentation
- [ ] API documentation (OpenAPI/Swagger)
- [ ] AI module mapping
- [ ] RAG explanation
- [ ] Test report (actual test execution results)
- [ ] README with complete setup procedure
- [ ] Demonstration instructions
- [ ] Known limitations documented

**Phase 8 Deliverables:**
- Fully runnable application
- All documentation complete and cross-referenced
- README with step-by-step setup instructions
- Docker configuration (when compatible)
- Deployment instructions
- Known limitations section (honest accounting of incomplete features)
- Demonstration script or guide

**Remaining Blockers from Phase 8:**
- Any incomplete functionality that must be documented as limitation
- Environment configuration issues preventing local run

---

## Phase 9 — Deployment Preparation

**Activities:**
- [ ] Backend startup instructions verified
- [ ] Frontend startup instructions verified
- [ ] MongoDB setup instructions verified
- [ ] Seed-data instructions verified
- [ ] RAG ingestion instructions verified
- [ ] Test commands verified
- [ ] Build commands verified
- [ ] Deployment instructions prepared
- [ ] Troubleshooting steps documented

**Phase 9 Deliverables:**
- Application runs locally from startup to functional state
- All environment examples (.env.example) created and reasonable
- Start/stop procedures documented
- Common issues and fixes documented

**Remaining Blockers from Phase 9:**
- Port conflicts or environment variable issues
- Database connection string configuration

---