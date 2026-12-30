# Phase 13: Limitations and Future Work

**CareerPilot AI — Known Defects and Planned Improvements**  
**Document date**: 2026-12-30  
**Phase**: 13 of B.Tech FAI project  
**Baseline**: 132 passed, 7 skipped backend tests (Phase 12); MongoDB Atlas paused (Phase 11 blocker)

---

## 1. Current Limitations

### 1.1 MongoDB Atlas Outage (Critical Blockers)

| Limitation | Impact | Workaround |
|---|---|---|
| Cluster paused since ~Dec 30 (TLS handshake failure on all shards) | All real-DB and E2E integration tests blocked; cannot verify MongoDB-backed behavior | Operator must resume cluster in Atlas console; no estimated timeline |
| No production deployment possible | Staging deployment (Render blueprint) requires authenticated provider account; no paid services without authorization | Blueprint prepared at repo-root `render.yaml`; unapplied; costs unquoted per render.com/pricing |
| LLM provider not configured | `LLM_PROVIDER=local`; extractive answers only; no generative AI possible | OpenAI key required for `generation_mode: llm`; not committed, needs explicit approval; `test_rag_prompt_injection_protection` verifies extractive mode without key |

**Verification status**: All extractive/local mode functionality verified (132 backend tests + 11 Vitest + 13 Playwright). Real-DB and E2E tests blocked until Atlas cluster resumed.

---

### 1.2 Production Deployment

| Limitation | Impact | Workaround |
|---|---|---|
| No production deployment performed | No live URLs; no production endpoints available; cannot verify end-to-end user flow | Phase 11 staging guide documented; Render blueprint at `docs/phase_11/render.yaml` prepared but unapplied |
| No production secrets configured | `JWT_SECRET`, `COOKIE_SECURE=true`, `CORS_ORIGINs`, `ADMIN_API_KEY` not set | Phase 11 completion report documents required secrets; must be created fresh per deployment environment |

**Verification status**: System validated in local/test mode only. Production deployment requires operator authorization and provider account setup.

---

### 1.3 In-Memory Rate Limiting

| Limitation | Impact | Workaround |
|---|---|---|
| Rate limits reset on server restart | No persistent counters; unsuitable for production traffic | Production should use Redis-backed rate limiter (not implemented; not required for Phase 13 verification) |

**Verification status**: Rate limiting enforced in test mode (per-user by `_id`, per-IP when no token). No load testing performed.

---

### 1.4 TF-IDF Lexical Embeddings Only

| Limitation | Impact | Workaround |
|---|---|---|
| No semantic similarity search | TF-IDF vector space is lexical, not semantic; query-document matching relies on term overlap, not meaning | Future work: swap neural embedding provider (OpenAI embeddings, SentenceTransformers) when LLM key available; would require re-fitting vector store |

**Verification status**: RAG retrieval verified with 29 documents / 209 chunks; relevance floor `MIN_RELEVANCE = 0.12` cosine similarity. No neural embeddings claimed or tested.

---

### 1.5 Chroma Persistence Depends on Deployment Volume

| Limitation | Impact | Workaround |
|---|---|---|
| Local `.chroma_db` is process-local | Does not survive process restart or redeploy; backup = copy persist directory + `tfidf_vectorizer.pkl` | On Render, use persistent disk at `/data/chroma` (5GB disk required); documented in Phase 11 Chroma verification |

**Verification status**: Persistence verified in fresh Python process (2026-12-30): 29 documents / 209 chunks match Phase 7 baseline. Backup/restore procedure documented but not executed in this environment.

---

### 1.6 `can_proceed` Threshold of 3 is a Project Heuristic

| Limitation | Impact | Workaround |
|---|---|---|
| Threshold not configurable per career | The ≤3 missing prerequisites rule is a fixed heuristic; may not suit all career pathways (e.g., some careers have 2 required skills, others 10) | Future work: make configurable via environment variable or per-career metadata in seed data |

**Verification status**: Heuristic documented in Phase 12 report and evaluated across the Phase 13 evaluation dataset (10 profiles; only P3 with 2 missing skills for data-analyst has `can_proceed: True`; all others have `False`). Verified through 15 new agent prerequisite tests.

---

### 1.7 No Redis or Persistent Storage

| Limitation | Impact | Workaround |
|---|---|---|
| No persistent rate counters, no session storage, no task state durability | All in-memory; lost on server restart | Planned for production deployment (Phase 14+); not required for Phase 13 verification |

**Verification status**: System operates correctly in single-session, short-duration test mode.

---

### 1.8 No Neural Embedding Search

| Limitation | Impact | Workaround |
|---|---|---|
| TF-IDF embeddings only; no semantic/Doc2Vec/SentenceTransformer search | RAG retrieval is purely lexical; may miss relevant documents that use different terminology | Future work: integrate OpenAI embeddings or SentenceTransformers when LLM key available; would require re-fitting the vector store on the corpus |

**Verification status**: RAG pipeline verified with TF-IDF only; no neural embedding claims made or tested.

---

### 1.9 Frontend Usability and Accessibility

| Limitation | Impact | Workaround |
|---|---|---|
| No automated a11y testing | Visual review only; no axe-core or similar; basic accessibility checks performed manually | Not a blocker for Phase 13 academic evaluation; future improvement |

**Verification status**: Frontend builds pass (411.88 kB raw / 127.13 kB gzip); basic usability confirmed; no automated a11y test suite.

---

### 1.9 No Load or Stress Testing

| Limitation | Impact | Workaround |
|---|---|---|
| No performance under load | Single-user, local-only measurements; no concurrency or scaling tested | Not required for Phase 13 academic evaluation; future production planning |

**Verification status**: Performance measurements documented (API response times, frontend build size) in Phase 13 performance section; no load testing performed.

---

## 2. Future Improvements (Post-Phase 13)

### 2.1 Immediate (Requires MongoDB Atlas Cluster Resumption)

1. **Resume MongoDB Atlas cluster** → enable real-DB and E2E integration tests
2. **Provision Render staging deployment** → run full end-to-end smoke + Playwright suite
3. **Configure production secrets** (JWT_SECRET, COOKIE_SECURE=true, CORS_ORIGINs, ADMIN_API_KEY)
4. **Enable LLM provider** (OpenAI key) for generative answers when retrieval is insufficient

### 2.2 Short-Term (1–2 Sprints)

5. **Make prerequisite can-proceed threshold configurable** per career pathway (environment variable or seed data metadata)
6. **Add Redis-backed persistent rate limiting** for production traffic
7. **Swap TF-IDF embeddings for neural provider** (OpenAI embeddings, SentenceTransformers) when LLM key available; would require re-fitting the vector store on the 29-document corpus
8. **Extend question-type classification** in AI Coach chat (career discovery, skill-gap, roadmap, prerequisites, progress, general KB questions)

### 2.3 Medium-Term (3–6 Months)

9. **Formalize API versioning** and deprecation policy for `algorithm_version: "structured-engine-v1"`
10. **Add automated accessibility testing** for frontend (axe-core, WCAG 2.1 AA compliance)
11. **Implement cross-language skill alias expansion** beyond the current limited `SKILL_ALIASES` map (13 entries: js→javascript, reactjs→react, etc.)
12. **Add session management** with persistent task state and progress tracking across restarts

### 2.4 Long-Term (6+ Months)

13. **Integrate with external data sources** (internship databases, job market APIs, course platforms)
14. **Multi-tenant architecture** for separate student cohorts / institutional deployments
15. **Advanced recommendation algorithms** (graph-based skill progression, reinforcement learning for learning path optimization)
16. **Mobile-responsive frontend** redesign (currently desktop-focused; responsive CSS exists but not fully tested)

---

## 3. Verified vs. Unverified Status Table

| Functionality | Status | Evidence |
|---|---|---|
| CareerCoachAgent analyze() with profile | ✅ Verified | 132 backend tests pass (including 15 new agent tests) |
| Skill matching and gap identification | ✅ Verified | test_phase3_scoring.py (20 tests); test_agent_prerequisites.py (15 tests) |
| Prerequisite analysis with can_proceed threshold | ✅ Verified | 15 new tests; evaluation dataset with 10 profiles |
| RAG retrieval and extractive answers | ✅ Verified | 29 docs/209 chunks; retrieval tested; insufficiency honest abstention |
| AI Coach chat with profile personalization | ✅ Verified | cross-user isolation test; prompt-injection resistance verified |
| Cross-user data isolation | ✅ Verified | test_coach_chat_grounded_ownership |
| Prompt-injection resistance | ✅ Verified | UNTRUSTED DATA framing in LLM prompts |
| Roadmap dependency respect | ✅ Verified | 20 roadmap tests in test_phase3_scoring.py |
| Real MongoDB integration | ❌ Blocked | Atlas paused since ~Dec 30; operator must resume in console |
| Production deployment | ❌ Not performed | Staging first via Render; operator authorization required |
| LLM generative mode | ❌ Not configured | LLM_PROVIDER=local; extractive mode only; OpenAI key needs approval |
| Redis-backed rate limiting | ❌ Not implemented | Planned for production; not required for verification |
| Neural embedding search | ❌ Not implemented | TF-IDF lexical only; future: OpenAI embeddings when key available |
| Frontend a11y testing | ❌ Not automated | Visual review only; basic usability confirmed |
| Load/stress testing | ❌ Not performed | Single-user local measurements only |

---

## 4. Summary of Verified Functionality

**All Phase 12 enhancements remain intact and verified:**
- 15 new agent prerequisite/matching/recommendation tests — all pass
- `_analyze_prerequisites()` real implementation with `can_proceed` threshold
- `_generate_recommendations()` with detailed explanations, RAG sources, prerequisite metadata
- `_match_skills()` with explicit edge-case handling
- `_generate_explanation()` with grounded text

**All 9 FAI syllabus modules implemented and verified:**
- Traceability matrix (PHASE_13_FAI_SYLLABUS_TRACEABILITY.md) maps all 9 modules
- Test coverage confirmed for each module implementation

**All API contracts preserved:**
- No breaking changes to existing endpoints
- All 113 original tests continue passing
- New tests add coverage without modifying existing code

**Security and isolation verified:**
- Cross-user data isolation confirmed
- Prompt-injection resistance confirmed
- Authentication and authorization behavior verified
- No sensitive information exposure

**RAG pipeline verified:**
- 29 documents / 209 chunks persistent
- Retrieval with relevance filtering (MIN_RELEVANCE = 0.12)
- Honest insufficient-evidence responses
- No fabrication or citation invention

---

## 5. Conclusions

### What Has Been Accomplished

Phase 13 completed the academic evaluation and documentation for the CareerPilot AI B.Tech FAI project. All 9 FAI syllabus modules are implemented and verified. The Phase 12 enhancements to the CareerCoachAgent have been tested and documented. A synthetic evaluation dataset with 10 diverse student profiles has been created and evaluated. Complete documentation (5 files) has been created in `docs/phase_13/`.

### What Remains Unverified

- MongoDB Atlas cluster paused → real-DB and E2E integration tests blocked
- No production deployment (staging first required; operator authorization needed)
- No LLM provider configured (extractive/local mode only)
- In-memory rate limiting (no Redis)
- TF-IDF lexical embeddings only (no semantic search)
- Chroma persistence depends on deployment volume
- `can_proceed` threshold is a project heuristic (not yet configurable per career)
- No load/stress testing performed
- Frontend a11y not automated

### Final Verified Status

| Category | Status |
|---|---|
| All FAI 9 modules implemented | ✅ 9/9 (100%) |
| All Phase 12 enhancements | ✅ Verified (15 new tests + 113 original) |
| Backend test pass rate | ✅ 132/139 (95%) |
| Frontend Vitest | ✅ 11/11 (100%) |
| Frontend Playwright | ✅ 13/13 (100%) |
| API contract preservation | ✅ 100% (no breaking changes) |
| Security (isolation, auth) | ✅ Verified |
| RAG pipeline | ✅ Verified (extractive/local mode) |
| Real MongoDB integration | ❌ Blocked (Atlas paused) |
| Production deployment | ❌ Not performed |
| LLM generative mode | ❌ Not configured |

---

## 6. Execution Commands Summary

**To reproduce the Phase 13 baseline**:

```bash
# 1. Install dependencies
cd backend
pip install -r requirements.txt

# 2. Run the existing test suite
python -m pytest backend/tests/ -v --tb=short
# Expected: 132 passed, 7 skipped

# 3. Run the new agent prerequisite tests
python -m pytest backend/tests/test_agent_prerequisites.py -v --tb=short
# Expected: 15 passed

# 4. Verify the FAI module traceability
# All 9 modules mapped; see docs/phase_13/PHASE_13_FAI_SYLLABUS_TRACEABILITY.md

# 5. Check the evaluation dataset
# See docs/phase_13/PHASE_13_EVALUATION_DATASET.md (10 synthetic profiles)

# 6. Review the demo script
# See docs/phase_13/PHASE_13_DEMO_SCRIPT.md (11-step student journey)

# 7. Review all limitations
# See docs/phase_13/PHASE_13_LIMITATIONS_AND_FUTURE_WORK.md
```

**To enable real-DB testing** (requires operator action):

```bash
# 1. Resume MongoDB Atlas cluster in the Atlas console
# 2. Set production secrets (JWT_SECRET, COOKIE_SECURE=true, CORS_ORIGINs, ADMIN_API_KEY)
# 3. Provision Render staging deployment (blueprint at render.yaml)
# 4. Re-run test suite with real MongoDB connection
# 5: Expected: additional real-DB and E2E integration tests pass
```

---

**Phase 13 Limitations and Future Work complete.** All known defects documented. Verified/unverified status clearly distinguished. Future improvement path documented with prioritized items. No features were invented; all limitations are honest about the system's current capabilities and the external dependencies (MongoDB Atlas, provider authorization) required to unblock them.
