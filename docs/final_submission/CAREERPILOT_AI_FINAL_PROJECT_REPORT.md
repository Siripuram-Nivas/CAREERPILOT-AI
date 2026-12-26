# CareerPilot AI — AI-Based Intelligent Career Guidance and Planning System

## Front Matter

### Title Page

**CareerPilot AI — AI-Based Intelligent Career Guidance and Planning System**

A B.Tech Computer Science and Engineering Project Report

| Field | Value |
|---|---|
| Student name(s) | *[To be filled by the institution/team — placeholder]* |
| Roll number(s) | *[Placeholder]* |
| Guide / Supervisor | *[Placeholder — name not supplied]* |
| Institution | *[Placeholder — college name not supplied]* |
| Academic year | *[Placeholder]* |
| Date | December 2026 |

### Certificate

*[Institution certificate placeholder — to be issued/typed by the college on official letterhead. No approval, signature, or college endorsement is claimed in this document.]*

### Declaration

*[Declaration placeholder — to be signed by the project team as per institutional format. This report describes work implemented and tested by the project team during the project period.]*

### Acknowledgement

*[Acknowledgement placeholder.]*

The authors thank the faculty, laboratory staff, and peers who guided this work, and the open-source communities behind FastAPI, React, MongoDB, Chroma, LangChain, and scikit-learn.

### Abstract

CareerPilot AI is a full-stack web application that helps college students discover suitable career paths, measure their current skills against career requirements, and follow a personalized, dependency-aware learning roadmap. A deterministic recommendation engine computes transparent compatibility scores from a student's confirmed proficiency, stated preferences, and profile evidence; a weekly scheduler allocates roadmap tasks within the student's available hours; a server-scored assessment engine estimates proficiency without exposing answers; and role-scoped analytics visualize progress. The system also implements the nine Fundamentals of AI (FAI) syllabus modules — intelligent agents, BFS, A*, minimax, inference, knowledge representation, state-space planning, Bayesian reasoning, and machine learning — exposed through an AI Lab, and a retrieval-augmented generation (RAG) pipeline over curated project knowledge with extractive grounded answers and genuine source citations. The application was verified with 117 backend tests (including real MongoDB Atlas integration), 11 frontend tests, and 13 browser end-to-end tests. It has **not** been deployed to a public hosting provider; deployment artifacts (Dockerfiles, CI, runbooks) are prepared and documented.

**Keywords:** career guidance, recommendation engine, skill-gap analysis, learning roadmap, RAG, MongoDB, FastAPI, React, FAI algorithms.

### Table of Contents

1. Introduction · 2. Problem Analysis and Existing System · 3. Requirements Specification · 4. System Architecture and Design · 5. Database Design · 6. Artificial Intelligence Methodology (Modules I–IX) · 7. Recommendation Engine · 8. RAG and LangChain · 9. Implementation · 10. Testing and Results · 11. Security and Privacy · 12. Deployment and Setup · 13. Limitations and Future Enhancements · 14. Conclusion · References · Appendices (diagrams, traceability, demo script, viva)

### List of Figures

Figure 1 System architecture · Figure 2 Frontend–backend communication · Figure 3 AI recommendation pipeline · Figure 4 RAG ingestion/retrieval · Figure 5 State-space planning · Figure 6 Registration/login sequence · Figure 7 Recommendation sequence · Figure 8 Roadmap generation sequence · Figure 9 Collection relationships · Figure 10 Deployment architecture · Screenshots 1–9 in Chapter 9. (Editable Mermaid sources in `diagrams/`.)

### List of Tables

Table 3.1 Functional requirements · Table 5.1 Collections · Table 6.1 FAI module mapping · Table 7.1 Scoring components · Table 10.1 Consolidated test results · Table 13.1 Limitations.

### Abbreviations

AI Artificial Intelligence · API Application Programming Interface · BFS Breadth-First Search · CORS Cross-Origin Resource Sharing · CSRF Cross-Site Request Forgery · CPT Conditional Probability Table · DB Database · ER Entity-Relationship · FAI Fundamentals of Artificial Intelligence · JWT JSON Web Token · LLM Large Language Model · MCQ Multiple-Choice Question · RAG Retrieval-Augmented Generation · REST Representational State Transfer · SPA Single-Page Application · SRS Software Requirements Specification · TF-IDF Term Frequency–Inverse Document Frequency · UI/UX User Interface/Experience · URL Uniform Resource Locator

---

## Chapter 1 — Introduction

### 1.1 Background

College students choose careers under uncertainty: course syllabi teach individual subjects, while employable roles demand combinations of skills with prerequisite structure. Generic advice ("learn Python") does not answer the questions students actually have: *Which career fits what I already know? What exactly am I missing? In what order should I learn it, given my weekly time budget? How do I know I have closed a gap?* CareerPilot AI answers those questions with data the student controls (their profile) and transparent algorithms whose outputs can be inspected, rather than a black-box ranking.

### 1.2 Problem statement

**College students lack a trustworthy, personalized system that (a) compares their confirmed skills with real career requirements, (b) explains career-fit scores, (c) sequences missing skills respecting prerequisites and available study time, and (d) verifies learning through assessment and tracked progress.**

### 1.3 Motivation

Career counselling capacity is limited, and static web pages cannot consider an individual student's proficiency. An AI-assisted system can — provided its scores are explainable, its knowledge base is curated, and its deterministic core (scores, schedules, task state) is never delegated to a language model.

### 1.4 Objectives

1. Let students register, maintain a structured skill profile, and own their data exclusively.
2. Compute explainable career-compatibility and skill-gap results from that profile against a curated knowledge base (Full Stack Developer, Data Analyst, AI/ML Engineer).
3. Generate dependency-aware, proficiency-adapted weekly learning roadmaps.
4. Assess skills with server-scored quizzes whose answers stay secret until submission.
5. Visualize progress with real, owner-scoped analytics.
6. Demonstrate the nine FAI syllabus algorithms through working backend executions in an AI Lab.
7. Ground an AI coach's answers in retrieved project knowledge with genuine citations, abstaining when evidence is insufficient.

### 1.5 Scope

In scope: the web application, REST APIs, MongoDB Atlas persistence, Chroma-based RAG over curated project documents, FAI demonstrations, container/CI/CD preparation. Out of scope: public deployment (none performed), real job-market data/salaries (never invented), neural embeddings, live LLM verification without credentials, and any employment guarantees.

### 1.6 Intended users

Primary: undergraduate CSE students planning skills. Secondary: faculty/mentors demonstrating AI algorithms in the AI Lab.

### 1.7 Expected outcomes

A student can register, describe their skills, receive ranked explainable career matches, see prioritized gaps, obtain a weekly roadmap that skips mastered topics, take quizzes, and watch analytics update — while a faculty member can run each FAI algorithm live from the same deployment.

---

## Chapter 2 — Problem Analysis and Existing System

Conventional career guidance (notice boards, one-to-one counselling, static websites, video recommendations) has structural limitations for this problem:

- **No per-student computation.** Static pages describe careers identically for everyone; they cannot compare a student's confirmed proficiency (e.g. "JavaScript: beginner") against a role's requirements.
- **Fragmented resources.** Learning material is scattered across courses and videos with no prerequisite ordering; students routinely attempt advanced topics before foundations.
- **Invisible gaps.** Without a structured profile and gap analysis, "weak in backend" remains a feeling rather than a prioritized, weighted list.
- **No time budgeting.** Advice rarely accounts for the student's actual available hours per week, so plans are abandoned.
- **Unverifiable progress.** Self-declared learning is not checked against assessments, and generic algorithmic recommendations (common in commercial platforms) expose neither their inputs nor their weights.

CareerPilot AI differs from a static career-information website in that every displayed number is computed from the logged-in student's own records by documented formulas (Chapter 7), tasks respect a prerequisite graph stored in the knowledge base (Chapter 6, Module VII), and progress is verified by server-scored assessment (Chapter 9).

*No statistics about commercial products or labour markets are claimed in this report, because none were measured.*

---

## Chapter 3 — Requirements Specification

### 3.1 Functional requirements

| ID | Requirement |
|----|-------------|
| FR-1 | Register/login/logout with validated credentials; duplicate emails rejected |
| FR-2 | Maintain a student profile (academic, skills+proficiency, projects, preferences, hours) with completion tracking |
| FR-3 | Browse/search careers and view required skills, prerequisites and learning tasks |
| FR-4 | Generate ranked, explainable career compatibility scores |
| FR-5 | Analyze skill gaps per career with severity and priority |
| FR-6 | Generate personalized, dependency-aware roadmaps with weekly schedules; update task status |
| FR-7 | Take skill assessments; server-side scoring; history; answer secrecy |
| FR-8 | View owner-scoped progress analytics (dashboard/skills/learning/assessments/roadmap) |
| FR-9 | Ask an AI coach grounded questions with source references or honest abstention |
| FR-10 | Run FAI demonstrations (Modules I–IX) against live backend algorithms |

### 3.2 Non-functional requirements

Security (bcrypt passwords, short-lived JWT access, HttpOnly rotating refresh cookies, CSRF/Origin checks, ownership on every record, rate limiting); privacy (only the owner's data is ever read; logs exclude secrets and chat text); reliability (real database ping drives health; safe 503s when MongoDB is down; extractive RAG fallback when no LLM is configured); maintainability (service layer separate from routes; pure-logic engines unit-tested); usability (responsive sidebar layout, loading/empty/error states on every page); performance (code-split bundles — entry gzip 127 kB); scalability considerations (single-instance in-memory rate limiting and local Chroma are documented limits, with Redis/volume migration paths specified).

### 3.3 Constraints and dependencies

MongoDB Atlas (cloud), persistent Chroma directory, Python 3.12 backend runtime (3.15 cannot install chromadb's `onnxruntime` wheel — verified), Node 22+ frontend toolchain, optional OpenAI-compatible LLM key (absent by default).

---

## Chapter 4 — System Architecture and Design

The system is a three-tier web application (Figure 1, `diagrams/01-system-architecture.mmd`):

- **Frontend** (`frontend/`): React 19 + TypeScript + Vite, Tailwind CSS v4 design tokens (cream `#F8F7F0`, forest `#166534`, mint accent `#A7F3D0`, charcoal `#202923`), React Router, TanStack Query, React Hook Form + Zod, Lucide icons, Recharts. Fixed 260px sidebar (collapsible, mobile drawer), route-level code splitting.
- **Backend** (`backend/`): FastAPI + Pydantic v2 REST API under `/api/v1`, organized as routes (`api/v1/`) → services (`services/`: profile, roadmap, scheduling, analytics, assessment, refresh tokens) → AI engines (`ai_engine/`) → persistence (`database/`). Structured request logging (request-id, method, path, status, duration) and a unified `{success,data|error}` envelope.
- **Storage:** MongoDB Atlas (operational data) and a persistent local Chroma store (vector index), deliberately separate systems with different lifecycles.
- **Security:** JWT access tokens (15 min) validated per request including a server-side token-version check; refresh tokens are opaque, SHA-256-hashed at rest, delivered only as HttpOnly cookies, rotated on every use with reuse detection; CSRF custom-header + Origin allowlist on cookie endpoints; explicit CORS origins; bcrypt-12 password hashing.

No distributed/microservice architecture is claimed: it is a modular monolith backend + SPA, which matches the project's scale and keeps deployment simple (Chapter 12).

---

## Chapter 5 — Database Design

MongoDB (Atlas) collections actually used (Figure 9):

| Collection | Purpose | Key fields / indexes |
|-----------|---------|----------------------|
| `users` | Accounts | `_id` (ObjectId), normalized unique `email`, `password_hash` (bcrypt), `is_active`, `jwt_token_version` |
| `student_profiles` | 1:1 profile per user | `user_id` unique → `users._id`; skill proficiency map, projects, preferences, hours, `current_roadmap_id` |
| `careers` | Knowledge base (seeded, labelled demonstration data) | unique `career_id`; required_skills[] with weights/prerequisites; learning_tasks[] |
| `skills` | Skill definitions (18 seeded) | unique `skill_id`; prerequisites, proficiency-level descriptions |
| `assessments` | Quiz attempts & manual records | `student_id` (owner), skill, scores, answers (answer keys stripped on read) |
| `roadmaps` | Generated roadmaps | `student_id`, `created_by`, embedded `tasks[]` (single source of task truth), `phases`, `milestones`, `already_mastered_tasks`, `schedule` |
| `progress` | Append-only progress log | `student_id`, task/roadmap ids, status, source (`progress_api`/`roadmap_task_update`) |
| `recommendation_history` | Recommendation runs | unique `analysis_id`, `student_id`, scores/breakdown snapshot |
| `refresh_tokens` | Refresh sessions | unique `token_hash`, `user_id`, `family_id`, status, expiry |
| `ai_execution_logs` | Indexed for future AI telemetry | currently **not written** by application code |

Relationships: `users` 1:1 `student_profiles`; `users` 1:N assessments/roadmaps/progress/recommendation_history/refresh_tokens; `careers.required_skills[].skill_id` → `skills.skill_id`; prerequisites form a DAG per career. Referential integrity is enforced in application logic (seed validation + owner filters); MongoDB has no foreign keys. Roadmap tasks are **embedded** in roadmap documents by deliberate Phase-4 decision (≤ ~40 tasks/roadmap is far below the 16 MB limit and makes task updates atomic); the former `roadmap_tasks` collection was deprecated and its indexes removed. The Chroma vector store is a separate persistent directory (collection `careerpilot_knowledge`), not part of MongoDB.

Validation is application-level (Pydantic `extra="forbid"` on identity-bearing inputs) plus unique/compound indexes (27 specs in `database/schemas.py`); no `$jsonSchema` validators are configured.

---

## Chapter 6 — Artificial Intelligence Methodology

Syllabus authority: `docs/AI_MODULE_MAPPING.md`. Each module below follows Concept → Purpose → Inputs → Processing → Output → Example → File/API → Evidence → Limitation.

### Module I — Career Coach Agent

An intelligent agent perceives its environment through sensors, acts through actuators, and is judged by performance measures. In CareerPilot: *environment* = the student's profile + career knowledge base; *sensors* = profile fields and assessment results; *actions* = recommendations, gap identification, next-step suggestions; *goals* = reduce skill gaps toward a target career; *performance measures* = backend compatibility scores and gap reduction. `CareerCoachAgent` (`ai_engine/agent.py`, endpoint `POST /ai-coach/analyze`) extracts profile evidence, matches skills per career with the deterministic scoring engine (Chapter 7), analyzes prerequisites, and explains the result. Verified: a Python/SQL/statistics profile ranks Data Analyst first (58.7% before preference/evidence). Limitation: stateless per request; no persistent goals/memory across sessions.

### Module II — BFS (Uninformed Search)

Breadth-first search explores level by level using a FIFO queue and a visited set, guaranteeing a shortest path (in edges) when one exists. Implementation: `ai_engine/search/bfs.py`, endpoint `POST /api/v1/ai-lab/bfs` with `{initial_state, goal_state, graph}`. Verified example: graph `A→B,C; B,C→D`, start A goal D → path `[A,B,D]`, search order `[A,B,C,D]`, 4 nodes expanded, `goal_reached=true`. Limitation: user-supplied graph; unweighted optimality only.

### Module III — A* Search

Informed search minimizing `f(n) = g(n) + h(n)`, where `g` is accumulated cost and `h` an admissible heuristic estimate of remaining cost; a priority queue expands the lowest-`f` node first. Implementation: `ai_engine/search/astar.py` (`POST /ai-lab/astar`) accepts weighted adjacency `[[neighbour, cost], …]` plus an optional heuristic map. Verified example (same graph weighted 1/2/1): path `[A,B,D]`, total cost 2, `h(D)=0`, explored `[A,B,D]`, 3 expansions, `optimal=true`. Limitation: heuristic quality is the caller's responsibility; no consistency check is performed.

### Module IV — Minimax (Optimal Decisions in Games)

For zero-sum games, MAX chooses moves maximizing utility and MIN minimizing it, recursively evaluating terminal utilities (+1 MAX win, −1 MIN win, 0 draw) — here over 3×3 Tic-Tac-Toe (`ai_engine/games/minimax_demo.py`, `POST /ai-lab/minimax`), with alpha-beta pruning (bounds passed down the recursion; subtrees cut when `α ≥ β`). Verified: board `XX·/OO·/...` with X to move → best move index 2 (row 0, col 2), value +1 (winning), 35 nodes explored. Terminal and invalid boards are handled explicitly. Limitation: Tic-Tac-Toe scope only; it does not influence career logic.

### Module V — Inference Engine

Forward chaining over facts and IF–THEN rules: rules whose premises are all present fire, their conclusions become new facts, and iteration continues to a fixed point. Implementation: `InferenceEngine` (`ai_engine/reasoning/inference_engine.py`, `POST /api/v1/ai-lab/inference`) with three career-guidance rules (html+css+js → `suggest_react_readiness`; python+sql+statistics → `suggest_data_analyst`; `prerequisite_not_met` → `identify_missing_prerequisite`). Verified: the three web facts derive exactly `suggest_react_readiness` with rule-level explanation; a single fact derives nothing (`no_match`). Limitation: small fixed hand-authored rule set; no negation or uncertainty.

### Module VI — Knowledge Representation

Knowledge is represented as structured records — career roles, skill objects with weights and proficiency expectations, prerequisite relationships, and learning tasks — queryable with traceable evidence (`ai_engine/knowledge/knowledge_base.py`, `GET /ai-lab/knowledge`, `POST /ai-lab/knowledge/query`). Verified: snapshot = 3 careers / 18 skills / explicit prerequisite+requires relationships; "prerequisites of react" → `[html, css, javascript]` with evidence `skills[react].prerequisite_skills`. This is a structured in-memory representation over seed records — **not** a graph database or formal ontology.

### Module VII — State-Space Planning

A STRIPS-style planner searches state space (BFS over states) for an action sequence from initial to goal state, where actions have preconditions and effects. Implementation: `ai_engine/planning/state_planner.py` (`POST /ai-lab/plan`) over the "Interview Ready" problem (`complete_dsa`; `become_interview_ready` needs DSA + mock interview). Verified: `{dsa:false, mock:true}` → plan `[complete_dsa, become_interview_ready]`; without the mock interview the goal is correctly reported unreachable with a reason. The product roadmap planner (Chapter 9) is a higher-level dependency scheduler and is deliberately distinct from this demonstrator.

### Module VIII — Bayesian Reasoning

Reasoning under uncertainty with a binary mastery variable: prior `P(high)=0.6`, evidence = assessment performance with CPT `P(good|high)=0.85, P(good|low)=0.30; P(partial|high)=0.10, P(partial|low)=0.50; P(poor|high)=0.05, P(poor|low)=0.20`. Posterior by Bayes' rule, normalized over {high, low} (`ai_engine/uncertainty/bayesian_network.py`). Verified: prior high + partial evidence → posterior 0.2308 (`low`), matching hand calculation (0.06/0.26); distributions sum to 1. These are educational model outputs, **not** verified skill measurements.

### Module IX — Machine Learning Career Classification

A scikit-learn `DecisionTreeClassifier` trained and evaluated (`quick_train`) on a **3-row synthetic** dataset (one per career class) with train-set accuracy 1.0 and a conservative halved test estimate (0.5) — the dataset is far too small for any real-world accuracy claim, and the report makes none. Prediction (`quick_predict`) is a documented **rule-based fallback** over the same feature patterns (e.g. python + ≥3 projects → AI/ML Engineer) with a fixed demo confidence of 0.7; it does not call the fitted tree, and both facts are stated in the UI. Features: interest flags, skill level (1–3), project experience, subject-preference flags; labels are LabelEncoder-encoded career names.

---

## Chapter 7 — Recommendation Engine

Five stages: (1) structured profile analysis, (2) rule-based skill matching, (3) prerequisite analysis, (4) RAG knowledge retrieval (Coach answers only), (5) explainable output. Stages 1–3 are deterministic Python (`ai_engine/recommendations/scoring.py`, version `structured-engine-v2`); no LLM output influences any number.

**Skill score** (per career, proficiency ordered unknown=0 < beginner=1 < intermediate=2 < advanced=3; only confirmed levels earn credit, capped at the requirement):

```
ratio(s)     = min(order(current) / order(required), 1)   if confirmed else 0
Skill Score  = 100 × Σ(weight_s × ratio_s) / Σ(weight_s)
```

Unknown/unassessed skills contribute 0 numerator with full denominator weight and are reported separately (`skills_unknown`) — never silently treated as proven-zero proficiency, and never confused with confirmed beginner.

**Career compatibility** (configurable weights, renormalized over available components):

```
Compatibility = (0.70·Skill + 0.15·Preference + 0.15·Evidence) / Σ(available weights)
```

Preference = 100 iff the career matches `target_career`/`career_preferences`; Evidence = share of required skills with a textual profile hit (exact or documented aliases such as `JS→javascript`, with traceable match details). Ranking: compatibility desc, skill score desc, career_id asc.

**Worked example (recomputed from the implementation):** profile html=advanced, css=intermediate, javascript=beginner, target=full-stack-developer, project technologies [React, JS]. Weights sum 50 (html4 css4 js9 react8 nodejs8 mongodb7 rest-api6 projects4; requirements beginner/beginner/intermediate×6…). Skill contributions: html 4×1 + css 4×1 + js 9×0.5 = 12.5 → **Skill Score 25.0%**. Preference 100 → Evidence 2/8 skills (javascript via alias `JS`, react exact) = 25%. Compatibility = 0.70×25 + 0.15×100 + 0.15×25 = **36.25%**. Matched = {html, css, javascript}; met = {html, css}; partial = {javascript}; missing = {react, nodejs, mongodb, rest-api, fullstack-projects}; top priority gaps by gap-priority score = nodejs, react, javascript, …

**Gap priority:** `priority_score = weight × (0.25 + 0.75 × (gap_levels/required_level)) × (1 + 0.10 × downstream_dependents)`, severity from gap levels (0 none, 1 low, 2 medium, 3 high). E.g. javascript (beginner→intermediate, weight 9, 4 dependents) scores 9 × 0.625 × 1.4 = **7.87**.

---

## Chapter 8 — RAG and LangChain

Pipeline: query validation → TF-IDF/Chroma retrieval (top-k=4, cosine, content dedup, relevance gate 0.12) → context construction (retrieved chunks delimited as **untrusted data** + deterministic profile facts) → generation → source attachment → structured logging (no query text).

- **Corpus:** 29 documents / 209 chunks — 8 curated design documents, seed-generated career knowledge (3 careers with skills/prerequisites/tasks/projects) and skill knowledge (18 skills), plus optional admin drop-ins (`backend/data/knowledge/`, md/txt/pdf via pypdf). Private student data, conversations, assessment answers and credential-like lines are excluded/filtered.
- **Chunking/metadata:** markdown-section-aware splitting (800 chars, 100 overlap); metadata = document_id, chunk_id, title, source_type, source_path, category, section, version, chunk_index. Ids are content-hash-derived; re-ingestion deletes then re-adds per document (verified stable counts).
- **Embeddings:** TF-IDF (sklearn, 1–2 grams, English stopwords) — **lexical vectorization, not neural semantic embeddings**. The fitted vectorizer is persisted beside the Chroma store so index and query always share one model. Warm retrieval latency measured ≈12 ms/query on this corpus.
- **Generation:** extractive by default (sentences quoted from retrieved chunks, labelled `generation_mode: extractive`). OpenAI mode (`LLM_PROVIDER=openai` + key, LangChain `ChatOpenAI`) is wired with the guarded system prompt, but **has not been verified with real credentials in this environment** — verified path sets `llm_available=false` in `/rag/status`.
- **Observed behavior:** "prerequisites for React" → Full Stack seed doc (0.23), grounded answer listing html/css/javascript; "compatibility formula" → design doc (0.18); "bake sourdough" → 0.0, `insufficient_evidence` with no sources; injection phrasing → abstention, system prompt never echoed.

---

## Chapter 9 — Implementation

Screens (real captures in `screenshots/`): public login/register with validation and show/hide password; onboarding + profile editing (personal/academic sections, skill-proficiency catalogue with custom skills, project editor, career preferences, completion meter); dashboard (owner metrics, top recommendation from history, current roadmap, weekly activity, latest assessment — all API data, empty states where absent); career discovery (search, detail dialog, two-career comparison table); recommendations (ranked cards, backend breakdown bars, evidence traces, "Why was this career recommended?" expander, history); skill-gap analysis (current-vs-required bars with unknown visually distinct, priority list); roadmap (phases/milestones timeline, task cards with blocked badges, weekly schedule table, reschedule); placement preparation (difficulty-balanced questions, navigation dots, confirm-before-submit, results separating observed/estimated/confirmed); analytics (Recharts weekly/activity/assessment charts); AI Coach (grounded chat with source list and retrieval status); AI Lab (Modules I–IX live panels); Settings.

Frontend architecture: one configured `fetch` client (envelope parsing, credentialed cookies, single-flight refresh), per-domain API services, TanStack Query caching with mutation invalidation, React Hook Form + Zod mirroring backend rules, and no business calculations in the browser.

![Login screen](screenshots/01-login.png)

![Dashboard](screenshots/02-dashboard.png)

![Recommendations](screenshots/03-recommendations.png)

![Skill gaps](screenshots/04-skill-gaps.png)

![Learning roadmap](screenshots/05-roadmap.png)

![Placement preparation](screenshots/06-placement.png)

![Analytics](screenshots/07-analytics.png)

![AI Coach](screenshots/08-ai-coach.png)

![AI Lab](screenshots/09-ai-lab.png)

---

## Chapter 10 — Testing and Results

Consolidated final verification (re-run 2026-12-27; counts are *final-suite* counts, not sums of historical phases):

| Layer | Suite | Result |
|-------|-------|--------|
| Backend unit + mocked API | pytest (no DB) | 111 passed, 7 skipped (6 real-DB opt-in + 1 LLM opt-in) |
| Backend real MongoDB | pytest with `RUN_MONGODB_INTEGRATION_TESTS=1` vs Atlas | **117 passed**, 1 skipped (LLM) |
| Frontend unit/component | Vitest + Testing Library (mocked fetch) | 11 passed |
| Browser E2E | Playwright Chromium (13 tests: auth, journey, responsive, axe) | 13 passed |
| Production build | `tsc -b && vite build` | succeeded (entry 411.88 kB / gzip 127.13 kB) |
| Live smoke | `scripts/smoke_test.py` vs Atlas | 18/18 PASS |
| RAG retrieval | ingestion/retrieval/injection probes (Phase 7 report) | relevant hits grounded; abstention correct |
| Real LLM | — | **not verified** (no credentials configured) |

Historical phase reports (Phases 2–8) record the incremental suites that led here; overlapping regression tests are counted once above. Test taxonomy: pure-logic unit tests (scoring/planner/minimax/bayesian), mocked-DB API tests (fake in-memory Mongo), real-DB integration tests (isolated `careerpilot_test_*` databases), browser E2E (Playwright, synthetic accounts), and live smoke checks. No test uses production records destructively.

---

## Chapter 11 — Security and Privacy

Passwords: bcrypt (cost 12; >72-byte inputs rejected explicitly). Sessions: 15-minute JWT access tokens validated per request against a server-side token version; refresh tokens are opaque, SHA-256-hashed at rest, HttpOnly + Path-scoped cookies, rotated on every use with reuse-revokes-all detection; logout revokes everything and clears the cookie. CSRF: custom-header requirement plus Origin allowlist on cookie endpoints; CORS restricted to explicit origins with credentials. Authorization: every student record query filters by the JWT subject's `_id`; client-supplied identity fields are ignored or rejected. Rate limiting: per-IP+email (auth), per-user (assessment/AI), refresh — in-memory per process (documented single-instance limitation). AI safety: retrieved text is untrusted data in prompts; ingestion is admin-key-gated and disabled when unset; scores/task state are deterministic-only; logs contain ids/status/durations, never secrets, tokens, URIs, or chat text; `.env` is git-ignored and no credentials exist in source or the frontend bundle.

---

## Chapter 12 — Deployment and Setup

**The application has not been deployed to a public hosting provider.** No deployment URL is claimed. What exists and was verified locally: Python **3.12** backend (3.15 cannot install the pinned chromadb stack — no onnxruntime cp315 wheel; clean-venv install on 3.12 verified), Node 22 (CI) frontend toolchain, MongoDB Atlas (seeded, indexes ensured), persistent Chroma volume strategy, Dockerfiles + compose (builds **not verified** — Docker was unavailable in the dev environment), and a GitHub Actions CI workflow (backend mocked + secret-gated real-MongoDB jobs, frontend typecheck/Vitest/build, secret-gated Playwright). Deployment, rollback, backup and smoke procedures are documented in `PRODUCTION_DEPLOYMENT_GUIDE.md`, `ROLLBACK_PROCEDURE.md`, and `PRODUCTION_SMOKE_TESTS.md`.

---

## Chapter 13 — Limitations and Future Enhancements

| Limitation (actual) | Future enhancement (proposed, not implemented) |
|---|---|
| No public deployment; Docker builds unverified | Provision a host, build images, deploy staging→production with smoke gates |
| Real LLM generation unverified (no key) | Configure `LLM_PROVIDER=openai`; run `scripts/verify_llm.py` (opt-in test exists) |
| TF-IDF lexical retrieval (not neural) | Evaluate neural embeddings with a measured relevance comparison before switching |
| Classifier: 3-row synthetic data; predict path is rule-based with fixed 0.7 confidence | Larger labelled dataset; use the trained tree for prediction; proper train/test split |
| Assessment bank: 54 questions, 3 per skill | Expand bank, item calibration, fuller adaptive testing |
| Minimax scoped to Tic-Tac-Toe; inference rule set is 3 hand-authored rules | Broader game/rule demonstrations if syllabus requires |
| Knowledge base is structured records, not a graph DB/ontology | Only if a future requirement genuinely needs graph queries |
| In-memory rate limiting (single instance) | Redis-backed shared counters when scaling out |
| Atlas backup/allowlist settings are console-side | Operator checklist in `MONGODB_PRODUCTION_CONFIGURATION.md`; restore drill |
| Accessibility verified by axe + keyboard test only | Manual screen-reader pass; full-page axe sweeps |

---

## Chapter 14 — Conclusion

CareerPilot AI meets its objectives: students can register, describe their skills, receive transparent ranked career matches, see prioritized gaps, follow a dependency-aware weekly roadmap that adapts to mastered topics, verify learning with server-scored assessments, and inspect honest analytics — while faculty can execute all nine FAI algorithms live (with the documented minimax/inference/knowledge implementations completed in Phase 7). Scores are deterministic and explainable; RAG answers cite genuine retrieved sources or abstain; and the verification story is exact: 117 backend tests pass against real MongoDB, 11 frontend tests and 13 browser tests pass, the production build succeeds, and an 18-step live smoke suite passes — with deployment, Docker builds, and live LLM generation explicitly **not** claimed. The next step is operator provisioning (host, secrets, Atlas hardening) followed by the staging smoke pass.

## References

1. FastAPI documentation. https://fastapi.tiangolo.com (accessed Dec 2026).
2. React documentation. https://react.dev (accessed Dec 2026).
3. MongoDB Atlas documentation. https://www.mongodb.com/docs/atlas (accessed Dec 2026).
4. LangChain documentation. https://python.langchain.com (accessed Dec 2026).
5. Chroma documentation. https://docs.trychroma.com (accessed Dec 2026).
6. scikit-learn user guide. https://scikit-learn.org/stable/user_guide.html (accessed Dec 2026).
7. Russell, S. & Norvig, P. Artificial Intelligence: A Modern Approach. Pearson, 4th edition, 2021. (Agent, search, games, inference, planning, Bayesian and ML foundations for Chapter 6.)
8. TanStack Query documentation. https://tanstack.com/query (accessed Dec 2026).
9. Playwright documentation. https://playwright.dev (accessed Dec 2026).
10. OWASP Cheat Sheet Series — CSRF Prevention & Session Management. https://cheatsheetseries.owasp.org (accessed Dec 2026).

*Bibliographic entries above are limited to well-known official documentation and textbook sources; no papers, DOIs, or institutional records are fabricated.*
