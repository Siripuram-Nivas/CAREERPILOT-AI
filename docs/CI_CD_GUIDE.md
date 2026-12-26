# CI/CD Guide

Workflow: `.github/workflows/ci.yml` (GitHub Actions; provider-neutral steps).

| Job | Runs | Secrets needed |
|-----|------|----------------|
| `backend` | Python 3.12, compileall static check, full mocked pytest suite | none |
| `backend-real-mongodb` | Real Atlas integration tests (`careerpilot_test_*` isolated DBs) | `MONGODB_TEST_URI` (job skipped when absent) |
| `frontend` | Node 22: `npm ci`, `tsc -b`, Vitest, production build | none |
| `e2e` | Seeds isolated test DB, installs Chromium, Playwright suites, uploads report artifact | `MONGODB_TEST_URI` (skipped when absent) |

Notes:
- No secret is echoed; the real-DB jobs only run when the secret exists and
  never touch the application database (`DATABASE_NAME=careerpilot_test` in CI).
- Playwright job seeds via `python -m app.database.seed` against the test URI
  and starts backend+frontend through Playwright `webServer` config.
- Local development needs no CI secrets: mocked suites + extractive RAG work
  offline (except optional Atlas).

## Release process (manual, no auto-deploy)

1. Green CI on the release commit (all four jobs or documented skips).
2. Tag the commit; build Docker images (`backend/Dockerfile`,
   `frontend/Dockerfile`) — verify with `scripts/smoke_test.py` against a
   staging instance first.
3. Promote staging → production by reconfiguring the same images with
   production env (secrets via host), keeping the Chroma volume.
4. Post-deploy: run smoke tests + `verify_llm.py`; watch `/health/ready`.
5. Rollback: `ROLLBACK_PROCEDURE.md` (image/tag rollback; data untouched).
