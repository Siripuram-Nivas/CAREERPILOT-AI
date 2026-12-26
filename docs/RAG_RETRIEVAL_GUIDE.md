# RAG Retrieval Guide

Retriever: `app/ai_engine/rag/generation.py:retrieve()` over the persistent
Chroma collection (cosine). Query → TF-IDF vector (persisted vectorizer) →
top-2k candidates → content dedup → top-k (`RAG_TOP_K`, default 4) with
per-hit metadata. Optional `category` filter (career/skill/design topics).

## Relevance gate

Similarity = `1 − distance`. Hits below **0.12** are discarded; if none
remain, the coach returns `retrieval_status: "insufficient_evidence"` with
empty sources and an honest "not in the knowledge base" answer. Measured
behavior on the built index (29 docs / 209 chunks):
- "What prerequisites for React?" → Full Stack Developer seed doc (0.23) ✓ grounded answer listing html/css/javascript
- "How is career compatibility calculated?" → Career Recommendation Design (0.18) ✓
- "How do I bake a sourdough loaf?" → best hit 0.0 → insufficient_evidence ✓
- Prompt-injection phrasing → best hit 0.11 → insufficient_evidence ✓

## Generation modes

- `extractive` (default, `LLM_PROVIDER` unset/local): selects the most
  query-relevant sentences from top chunks; citations are the chunk sources.
- `llm` (only `LLM_PROVIDER=openai` + key): LangChain ChatOpenAI under the
  guarded system prompt; retrieved text is delimited as untrusted data.
- `unavailable`: provider configured but call failed — response says so and
  still lists the retrieved sources. Mocked-provider tests are labelled
  `llm_provider: "mock"` internally and **not** claimed as real LLM verification.

## Tuning

Change `RAG_TOP_K` for breadth; raise the gate in `generation.MIN_RELEVANCE`
for stricter abstention. After any embedding-provider change, re-ingest
(both sides must share the model). Evaluate with the set in
`RAG_EVALUATION_REPORT.md` (also `tests/test_phase7.py`).
