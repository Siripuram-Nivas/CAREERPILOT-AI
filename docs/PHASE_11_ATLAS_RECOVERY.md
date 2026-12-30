# Phase 11 Atlas Recovery Investigation

## Status: NOT RECOVERED — operator action required

- Last verified healthy: 2026-12-26/27 (ping, seed, indexes, real tests, smoke 18/18).
- Since 2026-12-30: every connection attempt fails at the TLS handshake
  (`SSL: TLSV1_ALERT_INTERNAL_ERROR` on all three shards,
  `ServerSelectionTimeoutError` after 8–10 s timeouts, retried repeatedly).
- DNS resolves and hosts are reachable at TCP level; failure is at TLS
  negotiation with the cluster — the classic signature of a **paused/stopped
  free-tier cluster** (or cluster-side TLS termination during restore).
  Application-side causes were ruled out: same URI/code worked days earlier;
  a direct PyMongo ping outside the app fails identically.
- The application behaves correctly throughout: `/health/live` ok,
  `/health/ready` → `not_ready`, DB endpoints → safe `503` envelopes, no data fabricated.

## Required operator action (Atlas console — only the account owner can do this)

1. Open the Atlas console → cluster → if paused/stopped, **Resume** it and wait until it reports ACTIVE (can take several minutes).
2. Confirm **Network Access** still allows this machine's current public IP (re-allowlist if your IP changed).
3. Confirm the database user still exists with a valid password (unchanged).
4. Tell the agent "Atlas resumed" — then the recovery checklist below is re-run.

## Recovery checklist (run after resume; all read-mostly, nothing destructive)

```powershell
cd backend
python -c "from dotenv import load_dotenv; load_dotenv('.env', override=True); from pymongo import MongoClient; import os; print(MongoClient(os.environ['MONGODB_URI']).admin.command('ping'))"
python scripts/smoke_test.py                                        # 22 checks incl. cookie rotation
$env:RUN_MONGODB_INTEGRATION_TESTS="1"; python -m pytest tests/test_real_mongodb_integration.py -q   # isolated test DBs, dropped after
```

Expected: ping ok; indexes present; careers=3/skills=18 in the app DB; real tests 6 passed. Until step 1 happens, real-DB verification stays **blocked** (mocked suites remain green: 113-117 passed locally).
