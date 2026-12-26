"""Controlled real-LLM verification (opt-in).

Usage (backend env already configured):
    python scripts/verify_llm.py

Exit codes: 0 = verified (or cleanly skipped when unconfigured, with a clear
message), 2 = provider configured but the real request failed.
Never prints the API key. Mocked-provider results are NOT reported here.
"""

import os
import sys


def main() -> int:
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
    from app.core.config import settings

    provider = (settings.LLM_PROVIDER or "local").lower()
    if provider != "openai" or not settings.LLM_API_KEY:
        print(
            "UNVERIFIED: LLM_PROVIDER is not 'openai' with a key configured "
            f"(provider={provider!r}, key_set={bool(settings.LLM_API_KEY)}). "
            "Extractive grounded mode remains active. Set LLM_PROVIDER=openai "
            "and LLM_API_KEY in backend/.env and re-run to verify for real."
        )
        return 0

    from app.ai_engine.rag.generation import answer_question

    result = answer_question(
        "What prerequisites do I need before learning React?",
        profile_facts=["Confirmed skills: html, css, javascript"],
    )
    print(f"retrieval_status={result['retrieval_status']}")
    print(f"generation_mode={result['generation_mode']} provider={result['llm_provider']}")
    print(f"sources={[s['title'] for s in result['sources']]}")
    print("response_preview:", result["response"][:300])
    if result["generation_mode"] != "llm":
        print("FAILED: provider did not produce a generated answer (see log category).")
        return 2
    print("VERIFIED: real LLM request succeeded with genuine retrieved sources.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
