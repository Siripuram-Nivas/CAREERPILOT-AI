# Phase 14 — AI Career Coach Response Formatting and RAG Output

**Date:** 2026-12-31
**Scope:** Response generation + presentation only. TF-IDF/Chroma extractive
architecture unchanged; no LLM provider added; API contract preserved.

## Root cause

Traced flow: message → `POST /api/v1/ai-coach/chat` → profile facts →
`retrieve()` → `_extractive_answer()` → React `CareerCoachPage`.

Raw internal content entered the displayed answer at three points:

1. **`_extractive_answer()` (backend)** split chunks on punctuation/newlines
   and joined the first fragments verbatim. Seed-career lines
   (`- React (react): reach intermediate, weight 8, prerequisites: ...`),
   JSON-ish examples (`"answer": "...", "query": "..."`), markdown table
   rows (`| DATABASE_NAME | careerpilot | ...`) and concatenated headings
   all passed the old `len > 25` filter. It also appended a
   `Sources: <titles>` line into the answer text itself.
2. **Frontend meta string**: every assistant message rendered
   `retrieval: ok · generation: extractive (none) · N source chunk(s)` and
   `(relevance 0.42)` as ordinary text.
3. **Profile facts were ignored** by the extractive path, so answers claimed
   grounding without using the caller's verified facts.

### Before (live, reproduced before the fix)

```
Q: What skills are required for a Full Stack Developer?
 "answer": "According to the Full Stack Developer career description, the
 required skills include ...", "query": "What skills does a Full Stack
 Developer need?", Seeded ids: `full-stack-developer`, 3.4 `careers`
 (demonstration seed)

Sources: Database Schema § 3.4 `careers` ...; Rag Design § ...
```

```
Q: What is CareerPilot?
 CareerPilot AI - RAG Design Specification CareerPilot AI — Authentication
 Design (Phase 2) ... | `DATABASE_NAME` | `careerpilot` | Selected ...
```

### After (same questions, live)

```
Q: What prerequisites do I need before learning React?
Based on the knowledge base:

- React requires intermediate proficiency; its prerequisites are html, css, javascript.
- Full Stack Projects requires intermediate proficiency; its prerequisites are html, css, javascript, react, nodejs, mongodb, rest-api.
(Sources field: Full Stack Developer § Required skills)

Q: What skills are required for a Full Stack Developer?
Based on the knowledge base:

- Educational demonstration pathway for building web applications end to end: accessible interfaces with HTML/CSS/JavaScript and React, backend services with Node.js, REST APIs, and MongoDB persistence.

From your profile:

- Confirmed skills: html, css, javascript

Q: How do I bake a sourdough loaf at home?
I could not find relevant information in the CareerPilot knowledge base for
that question. ... (insufficient_evidence, sources: [])
```

## Changes

**`backend/app/ai_engine/rag/generation.py`**
- `_clean_sentence()`: normalizes whitespace/markdown markers; rewrites seed
  requirement lines into natural statements; rejects internal tokens
  (`learning_tasks`, `required_skills`, `document_id`, `target_career`, …),
  filenames (`.md/.txt/.pkl/.py`), dict/assignment reprs, table rows,
  schema-type lines, heading fragments (no sentence punctuation, trailing
  colon) and interrogative example sentences from design docs.
- `_sentences()`: cleaned + deduplicated by normalized key.
- Selection: stopword-filtered term overlap + named-entity boost
  (question entities and matching chunk titles) + per-chunk cap of 2;
  only near-best-overlap sentences are used.
- Candidate pool widened to `2 × RAG_TOP_K` for extractive selection (the
  best sentence often sits just outside top-k); reported `sources` are the
  chunks that actually contributed sentences, capped at `RAG_TOP_K`.
- Format: `Based on the knowledge base:` bullets, optional
  `From your profile:` bullets (facts shown only when they share vocabulary
  with the question). No `Sources:` line in the text.
- If nothing presentable survives cleaning, the coach abstains with the
  existing honest insufficient-evidence response and empty sources.
- `_sanitize_display_text()`: strips debug/table lines and trailing
  `Sources:` blocks from mock/LLM-path text (OpenAI path unchanged in
  architecture; still gated on `LLM_PROVIDER=openai` + key, which this
  project does not use).

**`frontend/src/pages/CoachLabSettingsPages.tsx`**
- Removed the `retrieval: … · generation: …` meta line and `(relevance …)`
  from source rows — technical metadata stays in the API response only.
- `AssistantText` renderer: paragraphs, bullet lists, section labels;
  defensively strips any trailing `Sources:` block.
- Sources rendered in a distinct bordered section (`Sources` heading,
  `Title § Section`, deduplicated) — never as conversational text.
- Sidebar, navigation, colors and chat layout unchanged.

**API contract impact:** none. `/chat` returns the same fields
(`response`, `sources`, `retrieval_status`, `generation_mode`,
`llm_provider`, `documents_retrieved`, `confidence`); only the *content* of
`response` changed (cleaner) and, on the extractive path,
`documents_retrieved` now counts chunks that contributed sentences.

## Tests executed (actual results)

Backend (new `tests/test_phase14_coach_format.py`, 7 tests + Phase 12
`test_agent_prerequisites.py`, 15 tests):
- `test_phase14 + test_agent_prerequisites`: **22 passed**.
- Targeted run `test_phase14 + test_phase7 + test_agent_prerequisites`:
  36 passed, 1 failed — the single failure was this phase's own new test
  expectation (a profile fact with zero vocabulary overlap was correctly
  omitted); test data fixed, then the 22-test run above passes clean.
- Phase 7 ownership/injection tests passed in that targeted run.

Full backend suite (`pytest backend/tests/`):
**113 passed, 31 failed, 7 skipped, 3 errors.** The failures are **not**
in Phase 14 files. Investigation of two representative failures
(`test_me_requires_valid_token`, `test_profile_requires_authentication`)
shows the working tree contains pre-existing **uncommitted guest-mode
changes** (not made in this phase): `backend/app/core/dependencies.py` now
returns a shared demo user instead of validating Bearer tokens, with
related edits in `profile.py`, `test_profile.py` and several frontend
files. Those changes break the auth/ownership/profile tests that assert
401-without-token. Additionally, the 3 errors + 4 failures in
`test_agent_rag.py` are the previously documented missing-fixture issue
(`client`/`fake_db`/`rag_dir` are class-attribute errors in that Phase 12
file). Phase 14 did not modify authentication, MongoDB configuration, or
any of those files, and did not revert the guest-mode work.

Frontend:
- `npm test`: **13/13 passed** (5 files), including new
  `coachFormat.test.tsx` (clean bullets, distinct Sources section, no
  `retrieval:`/`relevance` text) and the landing-page test.
- `npm run build`: success.

MongoDB/LLM honesty: all backend verification above uses the existing
FakeDatabase TestClient and mocked/unit generation paths. No real
MongoDB integration, live LLM request, or deployment is claimed. The
extractive/local architecture remains as verified in Phases 7–13.

## Remaining limitations

- Extractive selection is lexical (TF-IDF): for some phrasings the best
  chunk sits outside even the widened candidate pool, and the coach now
  abstains rather than showing a weak fragment (e.g. “What is
  CareerPilot?” → insufficient_evidence). This is honest but can feel
  terse.
- Requirement-line rewriting covers the seeded career-document format;
  other list formats are cleaned and filtered, not paraphrased.
- Profile facts are included by vocabulary overlap only; a relevant fact
  phrased with disjoint vocabulary will be omitted.
- The full backend suite cannot go green until the uncommitted guest-auth
  changes in the working tree are reconciled with the auth tests (or the
  tests updated with explicit approval), and the Phase 12
  `test_agent_rag.py` fixture definitions are fixed.
