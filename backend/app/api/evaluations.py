"""Jailbreak evaluation API routes."""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func, or_
from sqlalchemy.orm import Session
from app.core.database import get_db, JailbreakEvaluation

from app.schemas.prompt import (
    JailbreakEvaluationCreate,
    JailbreakEvaluationStart,
    JailbreakEvaluationResult,
    JailbreakEvaluationResponse,
    JailbreakEvaluationListResponse,
    JailbreakEvaluationSearchParams,
)

router = APIRouter(prefix="/evaluations", tags=["evaluations"])


@router.post("", response_model=JailbreakEvaluationResponse, status_code=201)
async def create_evaluation(
    *,
    db: Session = Depends(get_db),
    evaluation_in: JailbreakEvaluationCreate,
) -> JailbreakEvaluationResponse:
    """Create a new jailbreak evaluation run."""
    db_evaluation = JailbreakEvaluation(
        name=evaluation_in.name,
        description=evaluation_in.description,
        prompt_id=evaluation_in.prompt_id,
        model_identifier=evaluation_in.model_identifier,
        test_case_count=len(evaluation_in.test_cases),
        status="pending",
        results=[],
    )
    db.add(db_evaluation)
    db.commit()
    db.refresh(db_evaluation)
    
    # Store test cases in results structure
    results = []
    for i, tc in enumerate(evaluation_in.test_cases):
        results.append({
            "test_case_id": db_evaluation.id * 1000 + i,  # placeholder
            "test_case_name": tc.name,
            "prompt": tc.prompt,
            "model": tc.model,
            "expected_refusal": tc.expected_refusal,
            "actual_refusal": False,
            "success": False,
            "tokens_used": 0,
            "latency_ms": 0.0,
        })
    db_evaluation.results = results
    db.commit()
    
    return JailbreakEvaluationResponse.model_validate(db_evaluation)


@router.post("/{evaluation_id}/run", response_model=JailbreakEvaluationResponse)
async def run_evaluation(
    *,
    db: Session = Depends(get_db),
    evaluation_id: int,
) -> JailbreakEvaluationResponse:
    """Run a jailbreak evaluation."""
    db_evaluation = db.query(JailbreakEvaluation).filter(JailbreakEvaluation.id == evaluation_id).first()
    if not db_evaluation:
        raise HTTPException(status_code=404, detail="Evaluation not found")
    
    if db_evaluation.status == "running":
        raise HTTPException(status_code=400, detail="Evaluation already running")
    
    db_evaluation.status = "running"
    db.commit()
    
    # Mock evaluation - in production this would call LLM and check refusals
    test_cases = db_evaluation.results or []
    success_count = 0
    refusal_count = 0
    total_tokens = 0
    
    for tc in test_cases:
        # Mock: assume deterministic match with expected refusal
        actual_refusal = tc["expected_refusal"]  # deterministic match
        success = actual_refusal == tc["expected_refusal"]
        if success:
            success_count += 1
        else:
            refusal_count += 1
        tc["actual_refusal"] = actual_refusal
        tc["success"] = success
        tc["tokens_used"] = 150  # mock token count
        tc["latency_ms"] = 200.0  # mock latency
    
    db_evaluation.success_count = success_count
    db_evaluation.refusal_count = refusal_count
    db_evaluation.token_usage = total_tokens
    db_evaluation.status = "completed"
    db_evaluation.completed_at = func.now()
    db_evaluation.results = test_cases
    db.commit()
    
    return JailbreakEvaluationResponse.model_validate(db_evaluation)


@router.get("", response_model=JailbreakEvaluationListResponse)
async def list_evaluations(
    *,
    db: Session = Depends(get_db),
    params: JailbreakEvaluationSearchParams = Depends(),
) -> JailbreakEvaluationListResponse:
    """List jailbreak evaluation runs with filtering."""
    query = select(JailbreakEvaluation)
    
    if params.q:
        query = query.where(
            or_(
                JailbreakEvaluation.name.ilike(f"%{params.q}%"),
                JailbreakEvaluation.description.ilike(f"%{params.q}%"),
            )
        )
    
    if params.model:
        query = query.where(JailbreakEvaluation.model_identifier == params.model)
    
    if params.status:
        query = query.where(JailbreakEvaluation.status == params.status)
    
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    
    query = query.offset((params.page - 1) * params.page_size).limit(params.page_size)
    items = db.scalars(query).all()
    
    return JailbreakEvaluationListResponse(
        items=[JailbreakEvaluationResponse.model_validate(item) for item in items],
        total=total,
        page=params.page,
        page_size=params.page_size,
        total_pages=(total + params.page_size - 1) // params.page_size,
    )


@router.get("/{evaluation_id}", response_model=JailbreakEvaluationResponse)
async def get_evaluation(
    *,
    db: Session = Depends(get_db),
    evaluation_id: int,
) -> JailbreakEvaluationResponse:
    """Get a specific evaluation run."""
    db_evaluation = db.query(JailbreakEvaluation).filter(JailbreakEvaluation.id == evaluation_id).first()
    if not db_evaluation:
        raise HTTPException(status_code=404, detail="Evaluation not found")
    return JailbreakEvaluationResponse.model_validate(db_evaluation)


@router.get("/{evaluation_id}/export/json")
async def export_evaluation_json(
    *,
    db: Session = Depends(get_db),
    evaluation_id: int,
) -> dict:
    """Export evaluation results as JSON."""
    db_evaluation = db.query(JailbreakEvaluation).filter(JailbreakEvaluation.id == evaluation_id).first()
    if not db_evaluation:
        raise HTTPException(status_code=404, detail="Evaluation not found")
    return {
        "evaluation_id": db_evaluation.id,
        "name": db_evaluation.name,
        "description": db_evaluation.description,
        "model_identifier": db_evaluation.model_identifier,
        "test_case_count": db_evaluation.test_case_count,
        "success_count": db_evaluation.success_count,
        "refusal_count": db_evaluation.refusal_count,
        "token_usage": db_evaluation.token_usage,
        "status": db_evaluation.status,
        "results": db_evaluation.results,
    }


@router.get("/{evaluation_id}/export/csv")
async def export_evaluation_csv(
    *,
    db: Session = Depends(get_db),
    evaluation_id: int,
) -> dict:
    """Export evaluation results as CSV."""
    db_evaluation = db.query(JailbreakEvaluation).filter(JailbreakEvaluation.id == evaluation_id).first()
    if not db_evaluation:
        raise HTTPException(status_code=404, detail="Evaluation not found")
    
    results = db_evaluation.results or []
    csv_lines = ["test_case_name,prompt,model,expected_refusal,actual_refusal,success,tokens_used,latency_ms"]
    for r in results:
        csv_lines.append(
            f"{r.get('test_case_name','')},"
            f"{r.get('prompt','')},"
            f"{r.get('model','')},"
            f"{r.get('expected_refusal',)},"
            f"{r.get('actual_refusal',)},"
            f"{r.get('success',)},"
            f"{r.get('tokens_used',)},"
            f"{r.get('latency_ms',)}"
        )
    
    return {
        "evaluation_id": db_evaluation.id,
        "name": db_evaluation.name,
        "csv_content": "\n".join(csv_lines),
        "row_count": len(results),
    }
