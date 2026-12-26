# AI Career Coach Design (Phase 7)

Routes (`app/api/v1/ai_coach.py`): existing `POST /analyze` and
`POST /skill-gaps` contracts preserved; new `POST /chat`, `GET /rag/status`,
`POST /ingest` (admin-key).

## Chat flow

`POST /api/v1/ai-coach/chat {message, profile?}` (Bearer optional → rate-limited per user/IP):

1. Optional auth resolves the caller; profile facts are read from **that
   user's** DB profile (a supplied `profile` body is only a fallback when
   unauthenticated, mirroring the legacy endpoints).
2. Deterministic facts are computed in Python: confirmed skills, stated
   target, top recommendation + score (scoring engine), priority gaps for
   the target career, next roadmap tasks from the caller's own roadmap.
   These numbers are never produced or altered by generation.
3. RAG retrieval over the curated KB (`generation.answer_question`) with the
   untrusted-data prompt framing; extractive by default.
4. Response: `{response, sources[{title, section, document_id, chunk_id,
   relevance_score, …}], retrieval_status, generation_mode, llm_provider,
   documents_retrieved, confidence(0.8 grounded / 0.0 insufficient)}`.

Frontend (`CareerCoachPage`) renders sources + retrieval/generation metadata
under each assistant message; suggested-question chips are unchanged.

## Privacy & safety

- No other student's data is ever read (all queries keyed by caller `_id`;
  ingestion excludes profiles/conversations entirely).
- Only skill names, the target career, gap titles and next-task titles enter
  the prompt context — no emails/free-text profile fields are sent to any LLM.
- Query text is not logged (logs carry user id, status, doc count, source ids,
  provider, duration only).
- Prompt-injection: retrieved text is delimited + instructed-against; the
  deterministic facts and scores cannot be changed by generated text.
  Tested in `test_phase7.py` (adversarial queries → insufficient-evidence or
  guarded prompt capture; system prompt never echoed).

## Limitations

No real LLM is configured in this environment (`LLM_PROVIDER=local`): answers
are extractive compositions of retrieved sentences, labelled as such.
Enable `LLM_PROVIDER=openai` + `LLM_API_KEY` (+ `LLM_MODEL`) for model
generation; failures degrade to the honest unavailable response.
