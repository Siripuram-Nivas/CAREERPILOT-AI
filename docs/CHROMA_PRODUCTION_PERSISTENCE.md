# Chroma Production Persistence

## Current verified state

- Collection `careerpilot_knowledge`: **29 documents / 209 chunks**, TF-IDF lexical embeddings (not neural), cosine space.
- Persistence verified in tests: ingest → drop in-process caches → reopen same directory → identical chunk count and successful retrieval (`test_phase8_ops.py::test_chroma_persistence_across_reopen`). Readiness endpoint reported the store available even while MongoDB was unreachable (2026-12-30 probe).
- The fitted TF-IDF vectorizer (`tfidf_vectorizer.pkl`) lives beside the store and **must travel with it** — restoring one without the other breaks query embedding.

## Production rules

1. `CHROMA_PERSIST_DIRECTORY` must point at **durable storage** (volume/disk). On ephemeral hosts the index otherwise vanishes on redeploy — ingestion rebuilds it in ~1 s for this corpus, but that is a deliberate operator step, not silent startup behavior (the app never re-indexes at startup).
2. Single backend instance only (SQLite-backed local store; matches the in-memory rate-limiter architecture).
3. Backup = copy the whole persist directory (store + pickle). Restore = place it back, restart, verify `/api/v1/health/ready` vector_store counts + one coach query.
4. Never delete the production store during deploys; rollbacks are code-only.
5. Rebuild command (idempotent): `python -m app.ai_engine.rag.ingest`.

## Embedding upgrade path (documented, not taken)

Neural embeddings (e.g. a sentence-transformer model) were evaluated and **rejected for now**: multi-GB torch install + model download, index rebuild required, and no measured relevance gain on this small curated corpus (TF-IDF probes in `RAG_EVALUATION_REPORT.md` answer the evaluation questions correctly). Migration, if pursued: swap the provider behind `TfidfEmbeddings`' interface, delete the store, re-ingest, re-run `test_phase7.py` + probes, then compare top-1 relevance before/after.
