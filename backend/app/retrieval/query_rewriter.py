"""Query rewriting: turn conversational follow-ups into standalone search queries.

Uses the LLM when available; otherwise applies a lightweight rule-based rewrite.
"""

from __future__ import annotations

from app.config import get_settings
from app.providers import get_llm_provider


_REWRITE_SYSTEM = (
    "You rewrite conversational user questions into a single standalone "
    "search query suitable for document retrieval. Resolve pronouns and "
    "references to previous turns using the conversation history. Output ONLY "
    "the rewritten query, no explanation, no quotes."
)


class QueryRewriter:
    def __init__(self) -> None:
        self.settings = get_settings()
        self._llm = get_llm_provider()

    async def rewrite(
        self, question: str, conversation_history: list | None = None
    ) -> str:
        history = conversation_history or []
        if not history:
            # No context to resolve; return as-is (or lightly cleaned).
            return question.strip()

        messages = [
            {"role": "system", "content": _REWRITE_SYSTEM},
            {
                "role": "user",
                "content": (
                    "Conversation history:\n"
                    + "\n".join(f"{m.get('role')}: {m.get('content')}" for m in history[-6:])
                    + f"\n\nCurrent question: {question}\n"
                    "Standalone query:"
                ),
            },
        ]
        try:
            rewritten = await self._llm.chat(messages, temperature=0.0)
            rewritten = rewritten.strip().strip('"').strip()
            if rewritten:
                return rewritten
        except Exception:
            pass
        # Fallback: combine last user turn with current question.
        last_user = ""
        for m in reversed(history):
            if m.get("role") == "user":
                last_user = m.get("content", "")
                break
        if last_user:
            return f"{last_user} {question}".strip()
        return question.strip()
