# Rollback Procedure

## Principles

App rollback is **code-only**: MongoDB data and the Chroma volume are never
rewound by a rollback (no destructive migrations exist in this codebase;
seed/ingest are idempotent upserts). Roll back images, not data.

## Steps

1. **Identify target:** previous known-good image tag / git commit
   (tags: `git tag` continuous from each verified Phase milestone).
2. **Backend:** redeploy the previous backend image (or `git checkout <tag>`
   + restart uvicorn). Chroma volume stays mounted — the index format is
   unchanged across these versions; if the rollback crosses the Phase 7 RAG
   introduction, the older code simply ignores the store.
3. **Frontend:** redeploy the previous static build/image. No client state
   survives a deployment (access in memory, refresh cookie server-side), so
   users keep sessions if the backend version is compatible; if not, users
   re-login (refresh tokens from the newer backend remain valid — token
   format/storage did not change after Phase 6).
4. **Verify:** `GET /api/v1/health/ready`, then `scripts/smoke_test.py`,
   then one browser login.
5. **Communicate:** note the rolled-back version + reason in the release log.

## Data-level rollback (only if a bad migration ever ships)

Restore the Atlas snapshot taken before the release to a scratch cluster,
diff/validate, then switch `MONGODB_URI` — never overwrite production in
place without a verified snapshot. Chroma restore: recopy the backed-up
persist directory (store + `tfidf_vectorizer.pkl` together) or simply
re-run ingestion (`python -m app.ai_engine.rag.ingest`).
