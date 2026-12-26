# MongoDB Production Configuration

Verified from this environment: Atlas reachable, ping OK, required indexes
created by seed/startup (`create_indexes` idempotent), unique constraints
enforced (real tests). The URI lives only in `backend/.env` / host secrets.

## Operator checklist (Atlas console — not verifiable from the repo)

- [ ] Dedicated application user, least privilege: `readWrite` on
      `careerpilot` only (separate user from any admin account used in dev).
- [ ] Network access: allowlist only app-host egress IPs / VPC peering —
      never `0.0.0.0/0` in production.
- [ ] TLS: `mongodb+srv://` enforces TLS to the cluster; keep credentials out
      of logs (app never logs the URI) and rotate on staff change.
- [ ] Connection pooling: driver defaults (100/proc) are fine for single
      instance; cap via URI `maxPoolSize` if many replicas are ever run.
- [ ] Indexes: ensured at startup/seed (27 specs incl. unique email,
      token_hash, profile user_id, career/skill ids). Verify with
      `db.users.getIndexes()` equivalents after first deploy.

## Backup & restore (documented procedure — backups must be enabled by the operator)

1. Atlas → Backup → enable scheduled snapshots (daily recommended for this
   workload; retention per institution policy, e.g. 7–30 days). **Not claimed
   enabled by this repo** — check the console.
2. Restore drill: clone a snapshot to a scratch cluster, point
   `MONGODB_TEST_URI` at it, run `tests/test_real_mongodb_integration.py`,
   then delete the scratch cluster. Record the drill date here when done.
3. App-level safety: seed/ingest are idempotent upserts; no destructive
   migrations exist in the codebase. Never run tests with
   `MONGODB_TEST_DATABASE_NAME` equal to `DATABASE_NAME` (suite refuses).

## Connection failure behavior

Health reports `disconnected`/`degraded`; DB endpoints return safe `503`
envelopes; the app never fabricates data. Recovery is automatic on restart
once Atlas is reachable again (shared Motor client, fast server-selection
timeout by default).
