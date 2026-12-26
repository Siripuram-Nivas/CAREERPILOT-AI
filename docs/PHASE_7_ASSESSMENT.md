# Phase 7 Assessment (pre-implementation audit)

Date: 2026-12-26. Inspected: `ai_engine/**` (all 9 modules), `api/v1/ai_lab.py`
+ `ai_coach.py`, `docs/AI_MODULE_MAPPING.md` (FAI syllabus authority), config,
installed packages, frontend Coach/Lab pages, env (names only).

## Findings

| Area | State before Phase 7 |
|------|----------------------|
| Dependencies | **None of langchain/chroma/openai installed**; pypdf 7.4.2 present; no LLM keys in env (`.env` has Mongo/JWT only). Chroma dir `backend/chroma_db` empty. → Install pinned langchain-core 1.9.6 / langchain-chroma 1.2.0 / chromadb 1.5.9 / langchain-openai 1.8.11 (done; Python 3.15 required `--no-deps` + manual deps: pandas 3.1.2 wheel exists, several small deps installed explicitly). TF-IDF (sklearn, already present) chosen as embedding provider — no torch download, deterministic, same fitted vectorizer for index+query. Real LLM unverifiable without a key → extractive grounded mode + optional OpenAI provider. |
| Module IV Minimax | Placeholder returning `best_move: null`. Syllabus (AI_MODULE_MAPPING §IV): game trees, minimax, alpha-beta, Tic-Tac-Toe demo. → Implement real Tic-Tac-Toe minimax + alpha-beta. |
| Module V Inference | Engine complete (forward chaining, 3 career rules) but **no endpoint**. → `POST /api/v1/ai-lab/inference`. |
| Module VI Knowledge | `CareerKnowledgeBase` is a stub (`initialize()` no-op). Frontend used careers/skills APIs directly. → Implement KB over seed data (in-memory, documented as structured records — no graph DB/ontology claim) + query endpoint. |
| Module VII Planner | Endpoint + planner fixed in Phase 5; works (reachable/unreachable verified). Keep; frontend already displays sequence/actions. |
| Module VIII Bayesian | Works for good/poor evidence; syllabus CPT also defines `partial` (0.10/0.50) and `poor` (0.05/0.20) not implemented. → Add full CPT table. |
| Module IX Classifier | Real sklearn DecisionTree on 3-row synthetic data; predict fixed Phase 5. Limitations (tiny synthetic set, `test_accuracy = train*0.5` heuristic) must be documented/labelled in UI+docs. Keep algorithm as-is. |
| AI Coach | `/analyze` + `/skill-gaps` only; `sources` always `[]`; no RAG. → Add `/chat` with retrieval + deterministic profile facts; sources only when genuinely retrieved. |
| RAG | No ingestion, no collection, no retrieval code existed despite config keys. → Build ingest (curated docs + seed-generated knowledge), persistent Chroma, TF-IDF embeddings, dedup/upsert, admin-protected ingest endpoint + CLI. |

## Plan (implemented after this audit)

1. Minimax Tic-Tac-Toe (+alpha-beta) replacing placeholder response shape compatibly.
2. Inference endpoint wrapping the existing engine.
3. KnowledgeBase implementation over seed career/skill data + query endpoint.
4. Bayesian CPT completion (partial/poor) with normalization tests.
5. RAG package (`ai_engine/rag/`): TF-IDF embeddings, ingestion (md/txt/pdf, chunking, metadata, dedup), persistent Chroma, retriever with threshold + dedup, extractive/OpenAI generation with prompt-injection framing, structured logging.
6. Coach `/chat` (optional-auth; profile facts computed by deterministic engine only), `/rag/status`, admin `/ingest`.
7. Frontend: coach sources/status display, Lab IV (real board), V (inference UI), VI (knowledge query).
8. Tests: backend unit/API (minimax, inference, knowledge, bayesian, RAG ingest/retrieval/prompt-injection, coach ownership), evaluation set doc, full regressions, Playwright coach/lab journey updates.
