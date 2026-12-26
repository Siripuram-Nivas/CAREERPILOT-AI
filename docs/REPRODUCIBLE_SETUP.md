# Reproducible Setup (Phase 8 verified)

## Python backend — use Python 3.12

Python **3.15 cannot cleanly install the pinned stack**: `onnxruntime`
(chromadb dependency) publishes no cp315 wheel, so `pip install -r
requirements.txt` fails on 3.15 (Phase 7's `--no-deps` workaround is a dev
shortcut only). Python **3.12** is the supported production/dev runtime —
verified 2026-12-27: fresh venv → `pip install -r requirements.txt` succeeds
with plain pip (no flags), `import app.main` OK, tests pass in that venv.

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1          # Windows; source .venv/bin/activate on Linux/macOS
pip install -r requirements.txt
Copy-Item .env.example .env         # set MONGODB_URI, DATABASE_NAME, JWT_SECRET, ...
python -m app.database.seed         # needs reachable MongoDB
python -m app.ai_engine.rag.ingest  # build Chroma index (idempotent)
python -m uvicorn app.main:app --port 8000
python -m pytest tests -q           # mocked suites (no DB needed)
$env:RUN_MONGODB_INTEGRATION_TESTS="1"; python -m pytest tests/test_real_mongodb_integration.py -q
```

Dockerfile/CI pin `python:3.12-slim` / `setup-python 3.12` accordingly.
`backend/requirements.txt` pins direct dependencies with verified versions
(transitives resolve from wheels on 3.12).

## Frontend — Node 22

```powershell
cd frontend
npm ci            # lockfile-exact install (works on Node 22+; verified Node 26 locally, CI uses 22)
Copy-Item .env.example .env.local
npm run dev       # http://localhost:5173
npm test          # Vitest
npm run build     # tsc -b && vite build
npm run test:e2e  # Playwright (starts backend+frontend; needs backend/.env MongoDB)
```

## Verify a fresh clone

Backend import smoke: `python -c "import app.main"` from `backend/`.
Frontend: `npx tsc -b && npm test && npm run build`.
Health: `GET /api/v1/health/live` → ok; `/api/v1/health/ready` → db status.
