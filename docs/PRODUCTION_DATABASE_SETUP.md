# Production Database Setup (MongoDB Atlas)

## Current verified state

- Atlas cluster reachable and seeded during Phases 4–9 (ping/indexes/real tests passed 2026-12-26/27).
- **2026-12-30: cluster unreachable** — all shards fail TLS handshake (`TLSV1_ALERT_INTERNAL_ERROR`). Most likely cause: free-tier cluster paused after inactivity. Operator action: open the Atlas console, confirm cluster state, resume it, and confirm the dev machine's egress IP is allowlisted if it changed.

## Production checklist (operator, Atlas console)

1. **Separate production database** (`careerpilot_prod` or the existing `careerpilot` only after confirming it holds no test users worth excluding — test/E2E accounts from dev must not migrate; seed data (careers/skills) is idempotent and safe to re-create).
2. **Dedicated DB user** for the app: `readWrite` on the production database only; strong unique password stored in the host's secret manager (never in the repo/image).
3. **Network access:** allowlist only the backend host's egress IPs; remove `0.0.0.0/0` if present from dev experiments.
4. **TLS:** `mongodb+srv://` URI (already the format in use).
5. **Indexes:** app startup/seed ensures all 27 specs incl. uniques — verify post-deploy with `getIndexes()` spot-checks (users email, refresh_tokens hash).
6. **Backups:** enable scheduled snapshots in Atlas (daily; retention per institution policy). **Not verified enabled from here** — the repo cannot see console settings. Record frequency/retention here once set: _[operator to fill]_.
7. **Restore drill:** restore latest snapshot to a scratch cluster, point `MONGODB_TEST_URI` at it, run `tests/test_real_mongodb_integration.py`, delete scratch. Record date/result here once done: _[operator to fill]_.
8. **Pooling:** driver defaults suit a single instance; set `maxPoolSize` in the URI only if replicas are added later.

## Migrating seed data (only what's needed)

Run `python -m app.database.seed` against the production URI: upserts 18 skills + 3 careers, creates indexes, touches nothing else. Student records are **never** migrated by tooling — production starts empty by design.
