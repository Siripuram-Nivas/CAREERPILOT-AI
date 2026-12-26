# RAG Ingestion Guide

## Run ingestion

```powershell
cd backend
python -m app.ai_engine.rag.ingest     # CLI: builds/updates the persistent index
```

or via the admin endpoint (requires `ADMIN_API_KEY`):

```powershell
Invoke-RestMethod -Method Post http://localhost:8000/api/v1/ai-coach/ingest -Headers @{ "X-Admin-Key" = "<key>" }
```

Without `ADMIN_API_KEY` configured the endpoint is disabled (`503`); a wrong
key is `403`. Never commit the key.

## What gets ingested

1. Curated docs: `CAREER_RECOMMENDATION_DESIGN`, `SKILL_GAP_ANALYSIS_DESIGN`,
   `ROADMAP_GENERATION_DESIGN`, `ASSESSMENT_ENGINE_DESIGN`, `DATABASE_SCHEMA`,
   `AUTHENTICATION_DESIGN`, `STUDENT_PROFILE_DESIGN`, `RAG_DESIGN` (repo `docs/`).
2. Seed knowledge generated from `app.database.seed_data` (careers with
   required skills/prerequisites/tasks/projects; skills with proficiency levels).
3. Drop-ins: genuine `.md`/`.txt`/`.pdf` files under `backend/data/knowledge/`
   (PDF via pypdf). Do not place secrets, student data, or answer keys there —
   lines matching credential patterns are also filtered during cleaning.

## Processing

Discovery → validation (extension/readability) → cleaning (secret-line
filter) → markdown section split → `RecursiveCharacterTextSplitter`
(800 chars, 100 overlap) → metadata (`document_id, chunk_id, title,
source_type, source_path, category, section, version, chunk_index`) →
TF-IDF fit (persisted `tfidf_vectorizer.pkl`) → Chroma upsert.

## Idempotency / updates / rebuild

- `document_id` = slug + content-hash + version; chunk ids are content-hash
  derived. Re-ingesting deletes that document's old chunks (`where
  document_id`) and re-adds — counts stay stable (verified in tests).
- To rebuild from scratch without touching MongoDB: delete the Chroma
  persist directory contents and re-run ingestion. To change embedding
  provider/model: delete the store + `tfidf_vectorizer.pkl`, set the new
  provider, re-ingest (index and query must always share one model).
- Status check: `GET /api/v1/ai-coach/rag/status` → chunk/document counts,
  provider, generation mode (no secrets/URIs).
