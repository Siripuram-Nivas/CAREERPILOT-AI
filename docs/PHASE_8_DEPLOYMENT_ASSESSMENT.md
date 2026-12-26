# Phase 8 Deployment Assessment (pre-implementation audit)

Date: 2026-12-27. Inspected: both apps, configs, CI, docs, runtimes.

## Findings

| Area | State |
|------|-------|
| Deployment provider | **None configured** (no Docker, no hosting config, no deploy credentials). Deliverable = provider-neutral artifacts + docs; no live deployment claimed. |
| Python runtime | Dev machine: 3.15 only (initially). **Clean-venv install on 3.15 fails**: no `onnxruntime` cp315 wheel (chromadb dependency) — Phase 7 used `--no-deps` hacks. **Selected production runtime: Python 3.12** (all wheels exist). Installed 3.12.10 and verified a *clean* `pip install -r requirements.txt` + imports + 30 tests pass. |
| Node | v26 locally; production/CI pin Node 22 (Vite 7 supported). `npm ci` reproducible via lockfile. |
| MongoDB | Atlas reachable (verified ping/seed/indexes in Phase 4; re-verified Phase 8 smoke). App DB `careerpilot` seeded. Dedicated app user / IP allowlist / backup schedule are **Atlas-console settings not visible from this environment** — documented as operator checklist, not claimed. |
| Chroma | Persistent local dir (209 chunks), now volume-mounted in compose; ephemeral-filesystem hosts must mount a volume (documented). TF-IDF = lexical retrieval (not neural). |
| CORS/Cookies | Explicit origins + credentials; cookie Secure/SameSite env-configured (dev defaults Lax/False). Same-origin proxy recommended for prod. |
| Health | `/api/v1/health` (real ping) existed; no liveness/readiness split → added `/health/live` + `/health/ready`. |
| Logging | Structured request logs (request_id/method/path/status/ms; no secrets). No log aggregation configured (host-native retention documented). |
| CI | Workflow existed (backend/frontend/secret-gated real-Mongo + Playwright). Added static compile check. |
| Bundle | Entry 962 kB → after Phase 6 splitting 412 kB; Recharts chunk lazy (474 kB). |
| LLM | Provider wired, **no key configured** → unverified; extractive fallback is the live path. `scripts/verify_llm.py` prints UNVERIFIED cleanly. |
| Risks | Python-version drift (mitigated by pinning 3.12 everywhere), in-memory rate limits (single-instance only), Chroma on ephemeral FS (volume required), Atlas network/billing settings outside repo control, no rollback automation (documented manual procedure). |
