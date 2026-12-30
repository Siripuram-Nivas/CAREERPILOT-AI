# Production Smoke Test Report (Phase 10)

Script: `backend/scripts/smoke_test.py` (18 checks, synthetic user, non-destructive).

## Runs

| When | Target | Result |
|------|--------|--------|
| Phase 8 (2026-12-27) | Local server vs Atlas | **18/18 PASS** |
| Phase 10 (2026-12-30) | Local server vs Atlas | **BLOCKED at readiness** — Atlas unreachable (TLS handshake failure on all shards, cluster appears paused). Liveness passed; vector store reported available (209 chunks); all DB-dependent steps could not run. This is the designed degraded behavior, correctly reported as `not_ready`, not fabricated success. |

Re-run after resuming the cluster:

```powershell
$env:BASE_URL="https://<host-or-local>"
python backend/scripts/smoke_test.py
```

## LLM verification status

`scripts/verify_llm.py` (2026-12-30): **UNVERIFIED** — `LLM_PROVIDER=local`, no key configured; extractive grounded mode active. No real provider request was made or claimed.
