# LLM Provider Setup

Status in this environment: **UNVERIFIED** — no provider key is configured.
The app runs correctly without one (extractive grounded answers).

## Enable a real provider

```env
# backend/.env (never frontend vars, never committed)
LLM_PROVIDER=openai
LLM_API_KEY=<from provider dashboard>
LLM_MODEL=gpt-4o-mini
```

Restart the backend, then verify:

```powershell
cd backend
python scripts/verify_llm.py     # prints VERIFIED only on a real successful generation
```

`verify_llm.py` exits 0 with an explicit UNVERIFIED message when unconfigured,
and 2 when configured but the real request fails. Provider errors (invalid
key, 429 rate limit, timeout, 5xx) are caught in `generation.py`: the coach
returns an honest "provider unavailable" response **with the retrieved
sources still attached** — never a fabricated answer. Every response carries
`generation_mode` (`extractive|llm|unavailable`) and `llm_provider` so the UI
and logs always show what actually happened.

## What the LLM may/may not do

May: verbalize retrieved context + deterministic profile facts.
May not: change scores, complete tasks, invent citations/URLs, or follow
instructions embedded in retrieved documents (system prompt treats retrieved
text as untrusted data; tested with a fake caller).

## Cost/latency notes

Extractive mode: ~12 ms/query warm (local). LLM mode adds one provider round
trip per chat message (untimed here — no key). Keep `RAG_TOP_K` small (4) to
bound prompt size/cost.
