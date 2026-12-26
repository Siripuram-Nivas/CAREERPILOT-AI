# AI Security (Phase 7)

## Threats addressed

| Threat | Mitigation (implemented + tested where noted) |
|--------|------------------------------------------------|
| Prompt injection via retrieved docs | Retrieved text is wrapped in `<<<RETRIEVED_CONTEXT>>>` delimiters with a system instruction to treat it as untrusted data and ignore embedded instructions; extractive mode cannot follow instructions at all. Adversarial queries in tests return `insufficient_evidence` and never echo the system prompt. |
| Credential exfiltration via generation | Ingestion filters credential-like lines; system prompt forbids revealing instructions/secrets; responses are composed only from retrieved chunks + deterministic facts; no tokens/keys in prompts (profile facts = skill names/target/gaps/task titles only — no emails/free text). |
| LLM altering scores/tasks | Scores, gaps, roadmap state are computed by deterministic Python services and passed to generation as facts; generation output is text-only and writes nothing. Task completion requires the authenticated roadmap PATCH. |
| Cross-student leakage | Chat profile facts are keyed by the validated JWT user; unauthenticated calls get no DB profile. Ingestion excludes profiles/conversations/answers entirely. Tested with two users. |
| Unauthorized ingestion | `POST /ai-coach/ingest` requires `X-Admin-Key == ADMIN_API_KEY`; unset key → `503` disabled, wrong key → `403`. Status endpoint exposes counts/provider only. |
| Unsafe logs | Structured logs carry request_id, user id (or anonymous), retrieval status, doc count, source document ids, provider/mode, duration — never message text, tokens, keys, or profile contents. |
| Fake citations | Sources are attached verbatim from retrieval metadata; extractive answers cite chunk titles/sections; no URLs are ever generated. |

## Residual risks

- Extractive answers quote retrieved sentences — if a future drop-in document
  itself contains malicious instructions, extractive mode may quote them as
  content (labelled by source), which is why drop-in ingestion is admin-only.
- TF-IDF relevance gating (0.12) is heuristic; borderline queries may abstain
  or answer from weakly related chunks — sources are always shown for audit.
- No real LLM provider is configured in this environment, so LLM-mode prompt
  handling is verified via an injected fake caller, not a live model.
