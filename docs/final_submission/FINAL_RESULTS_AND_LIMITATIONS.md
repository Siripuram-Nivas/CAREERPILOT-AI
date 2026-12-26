# Final Results and Limitations

## Verified results (executed, 2026-12-27 unless noted)

| Area | Result |
|------|--------|
| Backend tests (mocked) | 111 passed, 7 skipped |
| Backend tests (real MongoDB Atlas enabled) | **117 passed**, 1 skipped (real-LLM opt-in) |
| Frontend Vitest | 11 passed |
| Playwright Chromium E2E | 13 passed |
| Production build | succeeded — entry 411.88 kB, gzip 127.13 kB |
| Live smoke (`scripts/smoke_test.py`) | 18/18 PASS |
| Clean-venv install (Python 3.12) | succeeded, imports + subset tests pass (3.15 cannot install the stack) |
| RAG index | 29 documents, 209 chunks, persistent Chroma; retrieval probes correct incl. abstention |

## Worked examples (recomputed from the implementation for the report)

- **Compatibility:** html=advanced, css=intermediate, js=beginner, target=Full Stack, project tech [React, JS] → skill 25.0%, preference 100%, evidence 25% (2/8) → **36.25%**.
- **Gap priority:** javascript beginner→intermediate, weight 9, 4 dependents → **7.87** (top-3 priority gaps: nodejs, react, javascript).
- **Roadmap:** mastered = [html, css] tasks; phases [js+mongodb] → [react+nodejs] → [rest-api] → [capstone]; 6-week schedule at 10 h/week.
- **BFS:** A→B→D, order A,B,C,D, 4 expanded. **A\*:** same path, cost 2, 3 expanded, optimal. **Minimax:** XX·/OO· → move 2, value +1, 35 nodes.
- **Inference:** html+css+js → `suggest_react_readiness`. **Bayesian:** prior high + partial → posterior 0.2308.
- **Classifier:** train accuracy 1.0 on 3-row synthetic set (test estimate 0.5); predict(Data Analyst pattern) → Data Analyst, confidence 0.7 (fixed demo value).
- **RAG:** React prerequisites → Full Stack seed doc (0.23) grounded answer; sourdough → insufficient_evidence; injection phrasing → abstention, system prompt never echoed.

## Limitations (disclosed, not hidden)

1. **Not deployed.** No hosting provider configured; Docker builds unverified (no Docker in dev env).
2. **No real LLM verified.** Extractive grounded mode is live; OpenAI path is wired + failure-handled but untested with credentials.
3. **TF-IDF is lexical**, not neural semantic retrieval; corpus is small (209 chunks).
4. **Classifier predict path is rule-based** with fixed 0.7 confidence; training data is 3 synthetic rows — no real-world accuracy exists.
5. **Assessment bank:** 54 MCQs (3/skill) — indicative, not psychometric; adaptive mode saturates at 2 difficulties.
6. **Minimax** is Tic-Tac-Toe-scoped; **inference** has 3 hand-authored rules; **knowledge base** is structured records, not a graph DB.
7. **Single-instance assumptions:** in-memory rate limiting; local Chroma dir needs a volume on ephemeral hosts.
8. **Atlas hardening** (dedicated user, network allowlist, backups) is operator/console-side — documented, not verifiable from the repo.
9. Accessibility: axe + keyboard checks pass; no screen-reader certification claimed.
