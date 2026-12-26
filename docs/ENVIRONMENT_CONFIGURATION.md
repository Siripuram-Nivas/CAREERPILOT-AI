# Environment Configuration

Single source of truth: `backend/.env.example` + `frontend/.env.example`.
Copy, fill secrets locally/host-side, never commit `.env`.

## Backend

| Variable | Default | Purpose |
|----------|---------|---------|
| `MONGODB_URI` | `mongodb://localhost:27017` | Atlas SRV in prod (secret) |
| `DATABASE_NAME` | `careerpilot` | Application database |
| `MONGODB_SERVER_SELECTION_TIMEOUT_MS` | 3000 | Fast degraded failure |
| `JWT_SECRET` | *(empty→ephemeral+warning)* | **Required in prod** |
| `JWT_ALGORITHM` | `HS256` | Access tokens |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | 15 | Access lifetime |
| `REFRESH_TOKEN_EXPIRE_DAYS` | 7 | Refresh cookie + token lifetime |
| `COOKIE_SECURE` | false | **true behind HTTPS** |
| `COOKIE_SAMESITE` | `lax` | `lax` same-site/proxy, `none` cross-site (+Secure) |
| `REFRESH_COOKIE_NAME` | `cp_refresh_token` | Cookie name |
| `CORS_ORIGINS` | localhost:5173,3000 | Exact frontend origins (credentials on) |
| `RATE_LIMIT_AUTH_PER_MINUTE` | 10 | IP+email scoped |
| `RATE_LIMIT_REFRESH_PER_MINUTE` | 20 | IP+token scoped |
| `RATE_LIMIT_ASSESSMENT_PER_MINUTE` | 20 | Per user |
| `RATE_LIMIT_AI_PER_MINUTE` | 20 | Per user/endpoint |
| `ADMIN_API_KEY` | unset (ingest disabled) | RAG ingestion gate |
| `LLM_PROVIDER` | `local` | `openai` enables model generation |
| `LLM_API_KEY` / `LLM_MODEL` | unset / `gpt-4o-mini` | Provider (secret) |
| `EMBEDDING_PROVIDER` | `huggingface` (legacy label) | Embeddings are TF-IDF in code; kept for compat |
| `CHROMA_PERSIST_DIRECTORY` | `./chroma_db` | Vector store (volume in prod) |
| `RAG_TOP_K` | 4 | Retrieval breadth |
| `LOG_LEVEL` | `INFO` | Logging |
| `MONGODB_TEST_URI`, `MONGODB_TEST_DATABASE_NAME`, `RUN_MONGODB_INTEGRATION_TESTS` | unset/0 | Real-DB test opt-in only |

## Frontend

| Variable | Default | Purpose |
|----------|---------|---------|
| `VITE_API_BASE_URL` | `http://localhost:8000` | Backend origin (public value, no secrets) |

## Startup validation

Missing `JWT_SECRET` → warning + ephemeral secret (dev only). OpenAI selected
without key → warning + extractive fallback. `ADMIN_API_KEY` unset → ingest
disabled (info log). `COOKIE_SECURE=false` → info log. No secret values are
ever logged.
