# Phase 11 Staging Smoke Report

Suite: `backend/scripts/smoke_test.py` (now 22 checks incl. A*/Bayesian/Planner/Classifier added in Phase 11).

## Results

| Run | Target | Result |
|-----|--------|--------|
| 2026-12-27 (Phase 8) | Local server vs Atlas | **18/18 PASS** (pre-extension suite) |
| 2026-12-30 (Phase 11) | Local server vs Atlas | **Blocked**: liveness PASS, readiness FAIL (`not_ready` — Atlas TLS handshake failure, cluster appears paused); script exits at the readiness check by design, DB-dependent steps not attempted |

No staging URL exists to smoke against yet (no provider deployed). The suite is the staging gate: after the operator resumes Atlas and provisions staging (Render blueprint), run:

```powershell
$env:BASE_URL="https://<staging-backend>"
python backend/scripts/smoke_test.py
# plus browser pass: E2E_BASE_URL=https://<staging-frontend> npm run test:e2e (from frontend/)
```

Expected when Atlas is healthy: all checks pass including grounded coach chat (extractive), BFS/A*/minimax/inference/planner/bayesian/classifier, cookie rotation and logout — each was individually verified live during Phases 7–8.
