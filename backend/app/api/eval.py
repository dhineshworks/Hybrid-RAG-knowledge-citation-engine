"""Evaluation API: batch dataset upload, run, and summary."""

from __future__ import annotations

import json
from typing import List, Optional

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.eval.runner import EvalRunner
from app.models import EvalCase, EvalSummary

router = APIRouter()

_runner = EvalRunner()


@router.post("/run", response_model=EvalSummary)
async def run_evaluation(file: UploadFile = File(...)):
    """Upload a JSON dataset: [{"id","question","ground_truth?"}, ...] and run batch eval."""
    data = await file.read()
    try:
        raw = json.loads(data.decode("utf-8"))
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Invalid JSON: {exc}")
    if not isinstance(raw, list):
        raise HTTPException(status_code=400, detail="Expected a JSON list of cases")

    cases: List[EvalCase] = []
    for i, item in enumerate(raw):
        if not isinstance(item, dict) or "question" not in item:
            raise HTTPException(status_code=400, detail=f"Case {i} missing 'question'")
        cases.append(
            EvalCase(
                id=str(item.get("id", i)),
                question=item["question"],
                ground_truth=item.get("ground_truth"),
            )
        )

    return await _runner.run_batch(cases)


@router.get("/summary", response_model=Optional[EvalSummary])
async def get_summary():
    return _runner.last_summary
