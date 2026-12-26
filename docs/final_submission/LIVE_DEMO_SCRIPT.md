# Live Demonstration Script (10–12 minutes)

Prerequisites: backend running with Atlas (`uvicorn` from `backend/` with `.env`),
frontend `npm run dev` at http://localhost:5173, Chroma ingested
(`GET /api/v1/ai-coach/rag/status` shows 209 chunks). Use a **synthetic demo
account only** (e.g. register fresh on the spot). Known-good fallback for every
step: the Playwright suite (`npm run test:e2e`) exercises the same paths.

| # | Screen | Action | Expected result | Talking point |
|---|--------|--------|------------------|---------------|
| 1 | Landing/Login | Introduce the problem: "students need fit + gaps + order + time" | Login page | Static sites can't personalize; we compute from *your* profile |
| 2 | Register | Create account (fresh email) | Lands on Onboarding with completion meter | Validation mirrors backend rules (8+ chars, letter+digit) |
| 3 | Onboarding | Set Python/SQL/Statistics levels, target Data Analyst, 10 h/week; Save & continue | Recommendations page | Proficiency is *confirmed* levels; unknown ≠ beginner |
| 4 | Recommendations | Generate; expand "Why was this career recommended?" | Ranked cards; breakdown bars (skill/preference/evidence) | Walk the exact formula: 0.70/0.15/0.15, renormalized — no LLM touches numbers |
| 5 | Skill Gaps | Open Data Analyst gaps | Bars: you vs required; priority list | Priority = weight × gap × downstream dependents |
| 6 | Roadmap | Generate (10 h/week) | Phases, milestones, mastered tasks skipped, weekly schedule | Kahn sequencing; dependencies strictly earlier weeks; estimates labelled |
| 7 | Roadmap | Tick the first available task | Checkbox checks; completion % updates | Backend is the authority; blocked tasks show why |
| 8 | Placement Prep | Begin Python quiz, answer all, Submit → confirm | Observed score + estimated mastery + confirmed proficiency shown separately | Answers never reach the browser before submission (show devtools network if asked) |
| 9 | Analytics | Open Progress Analytics | Charts from *your* records; insufficient-data notes where applicable | No fabricated trends |
| 10 | AI Coach | Ask "What prerequisites do I need before learning React?" | Grounded answer + **source list** (title/section/relevance) | RAG: retrieved chunks are untrusted data; deterministic facts injected |
| 11 | AI Lab — BFS/A* | Run defaults | BFS path A→B→D (order A,B,C,D); A* cost 2 optimal | Uninformed vs informed: queue vs f=g+h priority |
| 12 | AI Lab — Minimax/Inference/Planner/Bayes | Minimax winning board preset (XX·/OO·) → move 2; Inference preset facts → `suggest_react_readiness`; Planner with mock interview on/off; Bayesian prior high + partial → 0.2308 | Live backend outputs | Toggle mock interview off to show "unreachable + reason" |
| 13 | (Close) Classifier | Train, then predict with defaults | Accuracy on synthetic data + prediction with the synthetic-data caveat stated | Honesty point: demo dataset, rule-based predict fallback |

**Backup plan:** if Atlas is unreachable, narrate from `docs/final_submission/screenshots/`
(real captures) and run the unit-level demos via Swagger (`/docs`) against the
local process — BFS/A*/minimax/inference/bayesian/planner need no database.
Never demo on a real student's account.
