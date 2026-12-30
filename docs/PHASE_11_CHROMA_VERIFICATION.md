# Phase 11 Chroma Verification

Verified locally in a fresh Python process (2026-12-30), independent of the Atlas outage:

- Collection opens from the persistent directory: **29 documents / 209 chunks** (`index_stats()`), matching the Phase 7 baseline.
- Retrieval works after reopen: "What prerequisites do I need before learning React?" returns ranked hits with metadata (top hits vary slightly by k; sources are genuine indexed chunks).
- Reopen persistence is also covered by automated test (`test_chroma_persistence_across_reopen`): ingest → drop in-process caches → reopen → identical counts + retrieval.
- Re-ingestion remains idempotent (delete-by-document then add; stable counts verified Phase 7).

Production note: on Render the store lives on the persistent disk at `/data/chroma` (see `deploy/render.yaml`); the TF-IDF vectorizer pickle must stay beside the store. Backup = copy that directory; rebuild-from-scratch = `python -m app.ai_engine.rag.ingest`. Container-restart persistence on the actual host remains to be confirmed at first staging deploy (procedure in `CHROMA_PRODUCTION_PERSISTENCE.md`).
