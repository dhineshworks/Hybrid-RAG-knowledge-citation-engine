"""LLM-as-a-Judge evaluation metrics (RAGAS-style).

Each metric is scored 0.0-1.0 by the LLM with strict JSON output.
"""

from __future__ import annotations

import json
import re
from typing import List, Optional

from app.config import get_settings
from app.models import Chunk, EvalResult
from app.providers import get_llm_provider

_JSON_RE = re.compile(r"\{.*\}", re.DOTALL)


def _parse_score(text: str) -> Optional[float]:
    try:
        m = _JSON_RE.search(text)
        if not m:
            return None
        data = json.loads(m.group(0))
        score = data.get("score")
        if score is None:
            return None
        return max(0.0, min(1.0, float(score)))
    except Exception:
        return None


class Judge:
    def __init__(self) -> None:
        self.settings = get_settings()
        self._llm = get_llm_provider()

    async def _score(self, prompt: str) -> Optional[float]:
        try:
            text = await self._llm.chat(
                [{"role": "user", "content": prompt}], temperature=0.0
            )
            return _parse_score(text or "")
        except Exception:
            return None

    async def faithfulness(
        self, question: str, answer: str, context_chunks: List[Chunk]
    ) -> Optional[float]:
        context = "\n\n".join(
            f"[{i+1}] {c.text}" for i, c in enumerate(context_chunks)
        )
        prompt = (
            "You are a strict grader. Score the FAITHFULNESS of an answer to the retrieved context (0.0-1.0).\n"
            "Faithfulness = every factual claim in the answer is supported by the context. "
            "Penalize hallucinations and claims not present in the context.\n"
            f"\nQuestion: {question}\n"
            f"\nAnswer: {answer}\n"
            f"\nContext:\n{context}\n"
            "\nRespond ONLY with JSON: {\"score\": <0.0-1.0>, \"reason\": \"<brief>\"}"
        )
        return await self._score(prompt)

    async def answer_relevance(self, question: str, answer: str) -> Optional[float]:
        prompt = (
            "You are a strict grader. Score ANSWER RELEVANCE (0.0-1.0): how well does the answer "
            "address the specific question asked? Penalize evasive, off-topic, or incomplete answers.\n"
            f"\nQuestion: {question}\n"
            f"\nAnswer: {answer}\n"
            "\nRespond ONLY with JSON: {\"score\": <0.0-1.0>, \"reason\": \"<brief>\"}"
        )
        return await self._score(prompt)

    async def context_precision(
        self, question: str, context_chunks: List[Chunk], ground_truth: Optional[str] = None
    ) -> Optional[float]:
        context = "\n\n".join(
            f"[{i+1}] {c.text}" for i, c in enumerate(context_chunks)
        )
        gt = f"\nGround truth: {ground_truth}" if ground_truth else "\nGround truth: (not provided)"
        prompt = (
            "You are a strict grader. Score CONTEXT PRECISION (0.0-1.0): were the retrieved chunks "
            "actually relevant to answering the question? Reward chunks that contain answer-relevant "
            "information; penalize irrelevant or noisy chunks. "
            f"\nQuestion: {question}\n{gt}\n"
            f"\nRetrieved chunks:\n{context}\n"
            "\nRespond ONLY with JSON: {\"score\": <0.0-1.0>, \"reason\": \"<brief>\"}"
        )
        return await self._score(prompt)
