# Phase 7 Test Report

Date: 2026-12-26. All suites executed this phase.

## Results

| Suite | Result |
|-------|--------|
| Backend pytest (real MongoDB, `RUN_MONGODB_INTEGRATION_TESTS=1`) | **113 passed** (98 pre-existing + 15 Phase 7) |
| Frontend Vitest | **11 passed** |
| Playwright E2E (Chromium, live backend+Atlas) | **13 passed** (incl. grounded Coach chat step) |
| Production build (`tsc + vite build`) | **succeeded** |

## Phase 7 backend tests (`tests/test_phase7.py`, 15)

- Minimax: winning move, forced block, terminal win, draw, invalid board/player/counts (unit + API 422).
- Inference: rule1/rule2 activation, no-match, invalid facts 422 (unit + API).
- Knowledge: snapshot counts (3 careers/18 skills), prerequisites query, career_match, 404/422 paths.
- Bayesian: good/partial/poor posteriors match hand-computed CPT values, distributions normalize to 1, invalid inputs rejected (unit + API).
- RAG: ingestion (≥21 docs — 29 in the real index), chunk stability on re-ingest (dedup), retrieval top-hit relevance, insufficient-evidence for out-of-domain query, prompt-framing capture (untrusted-data delimiters), system prompt never echoed.
- Coach chat: grounded answer with genuine sources for the owner; other user's email/data absent; unanswerable → `insufficient_evidence` with no sources.
- Ingest endpoint: disabled without admin key (503), wrong key 403, correct key ingests; status endpoint exposes no secrets.
- Classifier: train metrics present; predict returns a known label + confidence in [0,1].

## RAG live verification (separate from pytest)

- CLI ingestion into the persistent store (`backend/chroma_db`): **29 documents, 209 chunks**, TF-IDF vectorizer persisted; `GET /ai-coach/rag/status` confirmed counts.
- Probe queries: prerequisites-for-React → Full Stack seed doc (0.23); compatibility formula → Career Recommendation Design (0.18); sourdough → 0.0/insufficient; injection phrasing → 0.11/insufficient.
- Real LLM generation: **not verified** (no provider key configured; extractive mode is the live path and is labelled as such in every response).

## Notes

- Two test-authoring bugs were caught and fixed during the phase (fake-LLM capture on an abstained query; path resolution for curated docs).
- Pre-existing suites unchanged in count: backend mocked+real 98 before Phase 7 additions.
