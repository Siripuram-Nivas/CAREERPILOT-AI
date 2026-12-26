# RAG Architecture (Phase 7)

Implementation: `backend/app/ai_engine/rag/` (`ingest.py`, `embeddings.py`,
`generation.py`), exposed via `app/api/v1/ai_coach.py`.

## Pipeline

```
Query → validation → TF-IDF/Chroma retrieval (top-k, cosine, dedup)
      → relevance gate (insufficient-evidence short-circuit)
      → context build (retrieved chunks as UNTRUSTED data + deterministic
        profile facts) → generation (extractive default | OpenAI if configured)
      → response validation (sources attached verbatim from retrieval)
      → structured log (request_id, user, status, docs, provider, ms — no query text)
```

## Components

- **Store:** LangChain Chroma (`langchain-chroma` 1.2.0) over chromadb 1.5.9,
  collection `careerpilot_knowledge`, `hnsw:space=cosine`, persisted at
  `CHROMA_PERSIST_DIRECTORY` (default `./chroma_db` under `backend/`).
  Built once by ingestion; startup never recreates it.
- **Embeddings:** `TfidfEmbeddings` (sklearn TF-IDF, 1–2 grams, English
  stopwords, sublinear TF, max 4000 features). The fitted vectorizer is
  pickled beside the store (`tfidf_vectorizer.pkl`) so index and query use
  the identical model. Provider is replaceable behind the LangChain
  `Embeddings` interface (e.g. OpenAI embeddings) — re-ingest required after swapping.
- **Generation:** extractive by default (deterministic sentence selection
  from retrieved chunks, honest `generation_mode: "extractive"`). With
  `LLM_PROVIDER=openai` + `LLM_API_KEY`, LangChain `ChatOpenAI` (model
  `LLM_MODEL`, temp 0) answers under a guarded system prompt; provider
  failures downgrade to an honest unavailable response with sources intact.
  No LangSmith required (tracing off by default).
- **Deterministic facts:** profile facts (confirmed skills, deterministic
  top recommendation + priority gaps, next roadmap tasks) are computed by
  the existing scoring/roadmap engine in Python and passed as structured
  facts — the LLM/extractive layer can only verbalize them, never alter scores.

## Knowledge sources (209 chunks / 29 documents at build time)

Curated project docs (recommendation/skill-gap/roadmap/assessment/database/
auth/profile/RAG design), seed-generated career+skill knowledge (18 skills,
3 careers from `seed_data`), and optional drop-ins in `backend/data/knowledge/`
(md/txt/pdf via pypdf). Excluded by construction: credentials/secrets lines
(filtered at cleaning), private profiles/conversations, assessment answers
(live DB data is never ingested).

## Retrieval behavior

Top-k (`RAG_TOP_K`, default 4) cosine hits, content-deduplicated, relevance
gate at similarity ≥ 0.12 — below that the coach answers
`insufficient_evidence` with no sources rather than guessing. Optional
category metadata filter supported in the retriever.

See `RAG_INGESTION_GUIDE.md`, `RAG_RETRIEVAL_GUIDE.md`, `AI_SECURITY.md`,
`RAG_EVALUATION_REPORT.md`.
