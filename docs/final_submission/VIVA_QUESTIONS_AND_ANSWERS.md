# Viva Questions and Answers

Rule for the student: answer only what you can demonstrate. Where a limitation is the honest answer, say so — the examiners reward accuracy over inflated claims.

## Project overview

**What is CareerPilot AI?** A full-stack web application that computes explainable, personalized career guidance — compatibility scores, skill gaps, dependency-aware weekly roadmaps, assessments and analytics — from a student's own profile, plus a live AI Lab demonstrating the nine FAI modules.

**What problem does it solve?** Students can't see how their current skills map to careers, what's missing in which order, or how it fits their weekly time. We compute exactly that from structured proficiency data instead of opinion.

**Who are the target users?** Undergraduate CSE students primarily; faculty for the AI Lab demonstrations.

**Main contribution?** The integration: a deterministic, transparent scoring/roadmap engine (no black box), server-scored assessments with answer secrecy, and RAG-grounded coach answers that abstain when evidence is insufficient — all verified by 117 backend + 11 frontend + 13 browser tests.

**Why is this an AI project and not just a website?** Because the core decisions are algorithmic: weighted inference over a knowledge base (recommendations/gaps), search/planning algorithms (BFS, A*, STRIPS planner, Kahn scheduling), probabilistic reasoning (Bayesian CPT), machine learning (classifier), and retrieval-augmented generation for the coach. The website is the delivery vehicle.

## Architecture

**Why React?** Component model + TypeScript types mirroring API contracts; Vite for fast dev/build; code-split routes keep the entry bundle at 412 kB.
**Why FastAPI?** Pydantic validation, dependency injection for the JWT current-user, async MongoDB via Motor, and auto-generated OpenAPI — one backend serves REST + typed schemas.
**Why MongoDB?** The data is document-shaped (profiles, embedded roadmap tasks) and schema-evolving during a student project; unique indexes enforce the few hard invariants (email, career/skill ids).
**Why Chroma?** Persistent local vector store with cosine search that needs no extra infrastructure; embeddings are TF-IDF in our implementation (lexical, not neural — say so plainly).
**Role of LangChain?** Orchestration only: document splitting, the Chroma vector-store wrapper, and the optional ChatOpenAI call. Retrieval logic, scoring and scheduling are our own deterministic code.
**Frontend vs backend responsibility?** Backend owns every number and state transition; the frontend renders and collects input. If you delete the frontend, all algorithms still work via the API (Swagger).

## AI algorithms

**Intelligent agent?** Sensors (profile), actions (recommendations/gaps/next steps), goals (close gaps toward a target), performance measures (compatibility score, gap reduction). CareerCoachAgent implements this loop statelessly per request.
**BFS?** FIFO queue + visited set; expands level by level; optimal in edges for unweighted graphs; complete. Example A→B→D with order A,B,C,D.
**A*?** f(n)=g(n)+h(n); priority queue; admissible heuristic here is caller-supplied remaining cost. Example: cost-2 path found expanding 3 nodes vs BFS's 4.
**Minimax?** Zero-sum game search: MAX maximizes utility (+1/0/−1), MIN minimizes; alpha-beta pruning cuts branches once bounds cross. Tic-Tac-Toe demo: XX·/OO· → move 2 wins.
**Inference?** Forward chaining: facts + IF–THEN rules fire when all premises hold; conclusions become facts. html+css+js ⇒ `suggest_react_readiness`.
**Knowledge representation?** Structured records (careers, skills, prerequisites, tasks) with explicit relationships and traceable query evidence — not a graph database; don't claim otherwise.
**State-space planning?** STRIPS actions (preconditions/effects) searched over states; we show reachable plans and unreachable goals with reasons. Distinct from the product roadmap scheduler (Kahn + weekly capacity).
**Bayesian reasoning?** Prior P(high)=0.6 updated by evidence via CPT likelihoods; posterior = likelihood×prior / evidence. Partial evidence drops 0.6 → 0.2308. It's an educational estimate, not a measurement.
**Learning agent?** The classifier trains a DecisionTree on a labelled synthetic dataset and evaluates it; prediction currently uses documented rule-based fallback over the same features. State the 3-row limitation yourself before the examiner finds it.

## Recommendation engine

**Compatibility formula?** Skill score = 100·Σ(weight·min(current/required,1))/Σweight. Compatibility = renormalized 0.70·skill + 0.15·preference + 0.15·evidence. Worked example is in the report (36.25%).
**Matched vs missing?** Matched = any confirmed proficiency; met = confirmed ≥ required; missing = absent or unknown. Unknown contributes 0 credit but is reported separately from confirmed beginner.
**Why prerequisites in scoring?** Gap priority multiplies by (1+0.1·downstream dependents): skills that unlock others get learned first — that's why javascript outranks equal-weight gaps.
**Explainability?** Every score ships its breakdown (component scores/weights, matched/met/partial/missing lists, evidence traces incl. alias rules like JS→javascript).
**Education-based scoring?** Deliberately none — no validated mapping exists in the knowledge base, so inventing weights would be fabrication.

## RAG

**What is RAG?** Retrieve relevant chunks from an index at query time and condition the answer on them, citing sources; abstain when retrieval is weak.
**Chunking?** Section-aware splits (800 chars/100 overlap) so citations can name document+section.
**Embeddings?** Here: TF-IDF vectors (lexical, word/ngram overlap with cosine similarity). Neural embeddings embed meaning; TF-IDF matches terms — cheaper, deterministic, no downloads, weaker on paraphrase. Say this explicitly.
**Chroma?** Persistent vector store (SQLite/HNSW on disk) queried by cosine distance; separate from MongoDB.
**Hallucination handling?** Extractive mode can only quote retrieved sentences; LLM mode is prompt-guarded (retrieved text = untrusted data), temperature 0, and failures degrade to an honest unavailable response with sources. Scores never come from the LLM.
**Insufficient evidence?** Relevance gate (cosine ≥0.12): below it we answer "not in the knowledge base" — demonstrated live with an off-topic food question.

## Database & security

**Why MongoDB?** Document-shaped profiles/roadmaps, flexible schema, Atlas free tier, unique indexes for invariants.
**JWT?** Signed, expiring (15 min) access tokens; every request re-validates signature, expiry, token version and account-active status server-side.
**Refresh tokens?** Long-lived opaque tokens, SHA-256 hashed at rest, used once (rotation); reuse of a spent token revokes all sessions (theft detection).
**Why HttpOnly cookies?** JavaScript cannot read them, so XSS can't exfiltrate the long-lived credential; the short access token lives only in memory. CSRF is handled by a custom header + Origin allowlist + SameSite.
**How are other students' records protected?** Every query filters by the JWT subject's id; client-supplied ids are ignored/rejected; cross-user tests prove isolation.

## Testing & deployment (difficult follow-ups)

**Unit vs integration vs E2E?** Unit = pure logic (scoring, minimax, scheduling); mocked-API = FastAPI with fake Mongo; integration = real Atlas with isolated test DBs; E2E = Playwright driving the real browser+backend. Counts: 117 backend (real), 11 Vitest, 13 Playwright.
**Why Docker?** Reproducible runtimes (the app needs Python 3.12 — 3.15 lacks an onnxruntime wheel, which we proved in a clean venv). Dockerfiles exist; builds were **not** run here (no Docker on the dev machine) — say exactly that.
**Has it been deployed?** No. It's deploy-ready (containers, CI, smoke suite 18/18 locally) but no provider was configured, so there's no live URL. Don't claim one.
**Is your ML accurate?** No claim: 3 synthetic training rows; prediction path is rule-based with a fixed demo confidence. The training pipeline itself (split-free tree fit + confusion matrix) is the demonstrable part.
**Is TF-IDF "semantic search"?** No — it's lexical. Neural embeddings are listed as future work with a measured-comparison requirement.
**What breaks first at scale?** In-memory rate limiting (per-process), Python-side analytics aggregation, single Chroma process — all documented with migration paths (Redis, aggregation pipelines, volume-backed store).

## Closing line for any question you cannot answer

"That part is documented as a limitation in Chapter 13 — the implemented behaviour is X, and the extension would be Y." Examiners accept this; inventing a feature they then ask you to demo is fatal.
