# Phase 11 CI Verification

Repository: https://github.com/Siripuram-Nivas/CAREERPILOT-AI (branch `main`).
Inspected via the GitHub Actions API on 2026-12-30 (`gh` CLI is not installed here; unauthenticated API read used).

## Finding: workflow never ran (Phases 6–10)

Runs for commits `d0792d0`, `a95b99c`, `d2c3bd0` all concluded **failure with zero jobs**. Root cause: job-level `if: ${{ secrets.MONGODB_TEST_URI != '' }}` — the `secrets` context is unavailable in job-level conditionals, so GitHub rejected the whole workflow at load time. The Phase 10 "CI job exists" claim was configuration, not execution.

## Fix (commit `a6aa2d4`, verified `ee4c475`)

- Removed both job-level `secrets` ifs; gating is now a first step writing a `configured` output, with every subsequent step conditioned on it (skipped steps = clean green job when the secret is absent).

## Verified run: `ee4c475` — completed **success**, all 5 jobs

| Job | Result | Evidence |
|-----|--------|----------|
| backend | success | Python 3.12, compileall, full mocked pytest suite passed |
| frontend | success | Node 22, `npm ci`, tsc, Vitest, production build |
| docker | success | **Both images built**; backend container liveness smoke passed |
| backend-real-mongodb | success (steps skipped) | `MONGODB_TEST_URI` secret not set — job correctly no-ops |
| e2e | success (steps skipped) | Same gate; Playwright not run in CI without the secret |

Earlier broken runs (`d0792d0`…`d2c3bd0`) remain as failure records — retained deliberately as evidence, not hidden.

## To activate the gated jobs

Add repository secret `MONGODB_TEST_URI` (staging/test Atlas URI) in GitHub repo settings. The real-Mongo and E2E jobs will then execute against isolated `careerpilot_test*` databases. No production credentials are needed for CI.
