# Production Smoke Tests

Script: `backend/scripts/smoke_test.py` (stdlib only, creates one synthetic
`smoke.<ts>@example.com` user; safe to re-run).

```powershell
$env:BASE_URL="https://<your-host>"   # or http://127.0.0.1:8000 locally
python backend/scripts/smoke_test.py
```

18 checks, first failure exits non-zero with the step name:
liveness · readiness (DB connected) · register · no refresh token in JSON ·
HttpOnly cookie set · me · profile patch · recommendations · skill gaps ·
roadmap generate+schedule · questions answer-safe · analytics · coach chat
grounded · BFS · minimax · inference · cookie refresh rotation · logout.

Verified locally 2026-12-27 against the real backend+Atlas: **all 18 PASS**
(also exercised via Playwright's 13 browser tests against the same backend).

Optional: `python backend/scripts/verify_llm.py` for the LLM provider
(prints UNVERIFIED cleanly when no key is configured — not a failure).

Browser-level smoke (frontend loads, routes resolve, no fatal JS errors) is
covered by the Playwright suite (`npm run test:e2e`) against the deployed
build when `E2E_BASE_URL` points at it — configuration in
`playwright.config.ts`.
