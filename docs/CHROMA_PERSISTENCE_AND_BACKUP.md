# Chroma Persistence and Backup (Phase 8)

## Current state (verified)

- Collection `careerpilot_knowledge`, cosine space, **29 documents / 209 chunks**,
  TF-IDF embeddings (lexical — NOT neural semantic embeddings).
- Persist directory: `CHROMA_PERSIST_DIRECTORY` (default `./chroma_db` under
  `backend/`; Docker: `/data/chroma` volume). Contains the Chroma SQLite/HNSW
  store plus `tfidf_vectorizer.pkl` (index and query MUST share this file).
- The store is built by ingestion and **not** recreated at startup; retrieval
  loads it read-only.

## Persistence requirements by host type

| Host type | Requirement |
|-----------|-------------|
| VM / bare metal | Any writable persistent dir; back it up with the host. |
| Containers with volumes (compose) | Mount `chroma_data:/data/chroma` (provided). |
| Ephemeral containers (serverless/scale-to-zero) | **Do not rely on local FS** — either mount durable storage or rebuild the index at deploy (ingestion is ~1 s for this corpus) and accept cold-start rebuild. |

## Backup / restore

Backup = copy the persist directory (store + pickle together — they are only
valid as a pair). Restore = place the copy at `CHROMA_PERSIST_DIRECTORY`,
restart, verify `GET /api/v1/ai-coach/rag/status` counts and
`GET /api/v1/health/ready` vector_store availability.

Full rebuild (always safe, data sources are in-repo):
`python -m app.ai_engine.rag.ingest` — idempotent upserts by document.

## Embedding evaluation (TF-IDF kept)

Measured baseline (this host): warm retrieval+answer ≈12 ms/query over 209
chunks; relevant queries rank the expected document first; out-of-domain and
injection queries abstain. A neural alternative (e.g. sentence-transformers)
was **not adopted**: it needs a multi-GB torch install + model download,
dimension/index rebuild, and quality was not measured to beat TF-IDF on this
small curated corpus. Revisit if the corpus grows or users report missed
paraphrases; migration path = swap `TfidfEmbeddings` behind the same
interface, delete the store, re-ingest, re-run `tests/test_phase7.py`.
