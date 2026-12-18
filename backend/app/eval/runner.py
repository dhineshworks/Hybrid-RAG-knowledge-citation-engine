"""Evaluation runner: batch JSON dataset + per-case scoring."""

from __future__ import annotations

import json
import time
from typing import List, Optional

import asyncio

from app.generation.prompt import build_messages
from app.models import EvalCase, EvalResult, EvalSummary
from app.providers import get_llm_provider
from app.eval.judge import Judge
from app.retrieval.pipeline import HybridRetriever


class EvalRunner:
    def __init__(self) -> None:
        self.retriever = HybridRetriever()
        self.llm = get_llm_provider()
        self.judge = Judge()
        self._last_summary: Optional[EvalSummary] = None

    async def run_case(self, case: EvalCase) -> EvalResult:
        t0 = time.perf_counter()
        trace = await self.retriever.retrieve(case.question)
        chunks = trace.candidates
        messages = build_messages(case.question, chunks)
        answer = await self.llm.chat(messages, temperature=0.2)
        latency_ms = round((time.perf_counter() - t0) * 1000, 2)

        # Run judges (concurrently where independent).
        faithfulness, answer_relevance, context_precision = await asyncio.gather(
            self.judge.faithfulness(case.question, answer, [c.chunk for c in chunks]),
            self.judge.answer_relevance(case.question, answer),
            self.judge.context_precision(
                case.question, [c.chunk for c in chunks], case.ground_truth
            ),
        )

        return EvalResult(
            case_id=case.id,
            question=case.question,
            answer=answer,
            faithfulness=faithfulness,
            answer_relevance=answer_relevance,
            context_precision=context_precision,
            latency_ms=latency_ms,
            retrieved_count=len(chunks),
        )

    async def run_batch(self, cases: List[EvalCase]) -> EvalSummary:
        results: List[EvalResult] = []
        for case in cases:
            results.append(await self.run_case(case))

        def avg(field) -> Optional[float]:
            vals = [getattr(r, field) for r in results if getattr(r, field) is not None]
            return sum(vals) / len(vals) if vals else None

        summary = EvalSummary(
            total_cases=len(results),
            avg_faithfulness=avg("faithfulness"),
            avg_answer_relevance=avg("answer_relevance"),
            avg_context_precision=avg("context_precision"),
            avg_latency_ms=round(sum(r.latency_ms for r in results) / len(results), 2) if results else 0.0,
            results=results,
        )
        self._last_summary = summary
        return summary

    @property
    def last_summary(self) -> Optional[EvalSummary]:
        return self._last_summary
