# Environment Configuration

Canonical templates: `backend/.env.example`, `frontend/.env.example`. Real
values live only in local `.env` files / host secret stores — never in git.

## Backend variables (actual `app/core/config.py` names)

| Variable | Default | Prod note |
|----------|---------|-----------|
| `MONGODB_URI` | `mongodb://localhost:27017` | Atlas SRV + dedicated prod user |
| `DATABASE_NAME` | `careerpilot` | Separate DBs: dev/staging/prod |
| `MONGODB_SERVER_SELECTION_TIMEOUT_MS` | 3000 | Degraded-mode responsiveness |
| `JWT_SECRET` | empty → ephemeral + warning | **Required, fresh random in prod** |
| `JWT_ALGORITHM` | `HS256` | — |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | 15 | Short-lived access |
| `REFRESH_TOKEN_EXPIRE_DAYS` | 7 | Cookie Max-Age matches |
| `COOKIE_SECURE` | false | **true on HTTPS** |
| `COOKIE_SAMESITE` | `lax` | `none` only cross-site (+Secure) |
| `REFRESH_COOKIE_NAME` | `cp_refresh_token` | — |
| `CORS_ORIGINS` | localhost:5173,3000 | Exact prod frontend origins |
| `RATE_LIMIT_AUTH_PER_MINUTE` | 10 | IP+email scoped |
| `RATE_LIMIT_REFRESH_PER_MINUTE` | 20 | IP+token scoped |
| `RATE_LIMIT_ASSESSMENT_PER_MINUTE` | 20 | Per user |
| `RATE_LIMIT_AI_PER_MINUTE` | 20 | Per user/endpoint |
| `ADMIN_API_KEY` | unset → ingestion disabled | Set only on the ingest-capable host |
| `LLM_PROVIDER` | `local` | `openai` enables model generation |
| `LLM_API_KEY`, `LLM_MODEL` | unset, `gpt-4o-mini` | Secret; backend-only |
| `EMBEDDING_PROVIDER` | legacy label | Embeddings in code are TF-IDF |
| `CHROMA_PERSIST_DIRECTORY` | `./chroma_db` | `/data/chroma` on Docker/volume hosts |
| `RAG_TOP_K` | 4 | Retrieval breadth |
| `LOG_LEVEL` | `INFO` | — |
| `MONGODB_TEST_URI`, `MONGODB_TEST_DATABASE_NAME`, `RUN_MONGODB_INTEGRATION_TESTS` | unset/0 | Test-only; DB name must differ from `DATABASE_NAME` |

## Frontend

| Variable | Default | Note |
|----------|---------|------|
| `VITE_API_BASE_URL` | `http://localhost:8000` | Public by design; no secrets ever |

## Environments

- **Development:** local MongoDB or Atlas dev cluster, `COOKIE_SECURE=false`, ephemeral JWT acceptable locally only.
- **Testing:** `MONGODB_TEST_URI` + isolated `careerpilot_test*` databases (dropped per test); CI secrets for real-DB jobs.
- **Staging:** separate Atlas database + Chroma volume + fresh JWT secret, synthetic accounts only.
- **Production:** separate database/user/secrets, `COOKIE_SECURE=true`, restricted Atlas network access, backups enabled (operator-verified in console).
