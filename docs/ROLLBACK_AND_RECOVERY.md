# Rollback and Recovery

## Code rollback (normal path — data untouched)

1. Redeploy the previous backend image/tag and frontend build.
2. Do **not** delete or re-seed MongoDB; do **not** delete the Chroma volume.
   Schema is backward compatible across released versions (new fields are additive).
3. Verify: `GET /api/v1/health/ready` → ready; run `scripts/smoke_test.py`; browser login.
4. Sessions: refresh cookies remain valid across rollbacks (same hashed-token design); if auth itself is the fault, bump deployment's `JWT_SECRET` only as a last resort (forces re-login) — note this also invalidates access tokens immediately.

Rollback status: **documented, not rehearsed against a live deployment** (none exists). The procedure is code-only and was validated by the same mechanisms as normal deploys (image tags + idempotent seed/ingest).

## Data recovery

- **MongoDB:** restore the Atlas snapshot to a scratch cluster first, validate with the real integration tests pointed at it (`MONGODB_TEST_URI`), then switch `MONGODB_URI`. Never overwrite production in place untested.
- **Chroma:** restore the persist-directory backup (store + `tfidf_vectorizer.pkl` together) or rebuild deterministically: `python -m app.ai_engine.rag.ingest` (~seconds at current corpus size). Verify via `/api/v1/ai-coach/rag/status` + one grounded chat probe.
- **Secrets rotation:** new `JWT_SECRET` invalidates access tokens (users re-login via refresh cookie only if still valid — rotating JWT secret also breaks refresh validation; expect a forced re-login wave). DB password rotation: update Atlas user password + host env, restart.
