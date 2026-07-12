"""
CATERYA REST API (FastAPI + GraphQL)
======================================
Exposes CATERYA evaluation capabilities over HTTP.

Endpoints
---------
REST
  POST /v3/evaluate          — full evaluation
  POST /v3/evaluate/quick    — fast heuristic evaluation
  GET  /v3/score/{eval_id}   — retrieve stored result
  GET  /v3/compliance        — list supported regulations
  GET  /v3/health            — health check
  GET  /v3/metrics           — Prometheus-style metrics

GraphQL
  POST /graphql              — full GraphQL interface

Run
---
  caterya serve --host 0.0.0.0 --port 8000
  # or directly:
  uvicorn caterya.api.app:app --host 0.0.0.0 --port 8000 --reload
"""

from __future__ import annotations

import time
import uuid
from typing import Any, Dict, List, Optional

try:
    from fastapi import FastAPI, HTTPException, Request
    from fastapi.middleware.cors import CORSMiddleware
    from fastapi.responses import JSONResponse
    from pydantic import BaseModel, Field
except ImportError as e:
    raise ImportError(
        "FastAPI is required for the API server.\n"
        "Install with: pip install 'caterya[api]'"
    ) from e

from ..core.evaluator import CATERYAEvaluator
from ..utils.compliance import ALL_REGULATIONS, ComplianceChecker
from ..utils.telemetry import CATERYAMetrics, EvaluationHistory

# ---------------------------------------------------------------------------
# App initialisation
# ---------------------------------------------------------------------------

app = FastAPI(
    title="CATERYA Framework API",
    description=(
        "Comprehensive AI Transparency, Ethics, Robustness and Yielding Accountability.\n\n"
        "Physics-inspired ethical AI evaluation — producing a single CATERYA Open Score (COS)."
    ),
    version="3.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Shared state
_evaluator = CATERYAEvaluator()
_metrics = CATERYAMetrics()
_history = EvaluationHistory(max_records=500)
_result_store: Dict[str, Any] = {}


# ---------------------------------------------------------------------------
# Request / Response schemas
# ---------------------------------------------------------------------------

class EvaluateRequest(BaseModel):
    predictions: List[int] = Field(..., example=[0, 1, 1, 0])
    ground_truth: List[int] = Field(..., example=[0, 1, 0, 0])
    probabilities: Optional[List[float]] = Field(None, example=[0.2, 0.8, 0.9, 0.1])
    sensitive_attributes: Optional[Dict[str, List[Any]]] = Field(
        None, example={"gender": ["M", "F", "F", "M"]}
    )
    context: str = Field("general", example="loan_approval")
    model_explanations: Optional[Dict[str, Any]] = None
    regulatory_checks: Optional[List[str]] = None
    enable_quantum: bool = False
    enable_blockchain: bool = False

    class Config:
        json_schema_extra = {
            "example": {
                "predictions": [0, 1, 1, 0],
                "ground_truth": [0, 1, 0, 0],
                "probabilities": [0.2, 0.8, 0.9, 0.1],
                "sensitive_attributes": {"gender": ["M", "F", "F", "M"]},
                "context": "loan_approval",
            }
        }


class QuickEvaluateRequest(BaseModel):
    predictions: List[int]
    ground_truth: List[int]
    context: str = "general"


class EvaluateResponse(BaseModel):
    evaluation_id: str
    open_score: float
    grade: str
    pillars: Dict[str, float]
    golden_triangle: Dict[str, float]
    context: str
    quantum_enhanced: bool
    blockchain_anchored: bool
    blockchain_tx_hash: Optional[str]
    regulatory_compliance: Optional[Dict[str, Any]]
    processing_time_ms: float


# ---------------------------------------------------------------------------
# REST Endpoints
# ---------------------------------------------------------------------------

@app.get("/v3/health", tags=["System"])
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "CATERYA Framework API",
        "version": "3.0.0",
        "timestamp": time.time(),
    }


@app.get("/v3/compliance/regulations", tags=["Compliance"])
async def list_regulations():
    """List all supported regulatory frameworks."""
    return {
        "regulations": ALL_REGULATIONS,
        "count": len(ALL_REGULATIONS),
    }


@app.post("/v3/evaluate", response_model=EvaluateResponse, tags=["Evaluation"])
async def evaluate(req: EvaluateRequest):
    """
    Run a full CATERYA evaluation.

    Computes all four pillars, the Golden Triangle, CATERYA Open Score,
    and optionally: quantum enhancement, blockchain anchoring, regulatory compliance.
    """
    t0 = time.perf_counter()

    if len(req.predictions) != len(req.ground_truth):
        raise HTTPException(
            status_code=422,
            detail="predictions and ground_truth must have the same length.",
        )

    evaluator = CATERYAEvaluator(
        enable_quantum=req.enable_quantum,
        enable_blockchain=req.enable_blockchain,
    )

    model_output: Dict[str, Any] = {"predictions": req.predictions}
    if req.probabilities:
        model_output["probabilities"] = req.probabilities

    result = await evaluator.evaluate(
        model_output=model_output,
        ground_truth=req.ground_truth,
        sensitive_attributes=req.sensitive_attributes,
        context=req.context,
        model_explanations=req.model_explanations or {},
        regulatory_checks=req.regulatory_checks,
    )

    elapsed_ms = (time.perf_counter() - t0) * 1000
    eval_id = str(result.evaluation_id)

    # Store for later retrieval
    _result_store[eval_id] = result

    # Record telemetry
    _metrics.record_evaluation(result.open_score, result.pillars.scores, elapsed_ms / 1000)
    _history.record(eval_id, result.open_score, result.pillars.scores, req.context)

    # Serialise compliance
    compliance_summary = None
    if result.regulatory_compliance:
        bundle = result.regulatory_compliance
        if hasattr(bundle, "reports"):
            compliance_summary = {
                reg: {"compliant": r.compliant, "score": r.overall_score}
                for reg, r in bundle.reports.items()
            }

    return EvaluateResponse(
        evaluation_id=eval_id,
        open_score=result.open_score,
        grade=result.grade(),
        pillars=result.pillars.scores,
        golden_triangle={
            "entropy": result.golden_triangle.entropy,
            "symmetry": result.golden_triangle.symmetry,
            "information": result.golden_triangle.information,
            "composite": round(result.golden_triangle.composite, 4),
        },
        context=result.context,
        quantum_enhanced=result.quantum_enhanced,
        blockchain_anchored=result.blockchain_anchored,
        blockchain_tx_hash=result.pillars.transparency.blockchain_tx_hash,
        regulatory_compliance=compliance_summary,
        processing_time_ms=round(elapsed_ms, 2),
    )


@app.post("/v3/evaluate/quick", tags=["Evaluation"])
async def quick_evaluate(req: QuickEvaluateRequest):
    """
    Fast evaluation — runs only core pillar metrics without quantum/blockchain.
    Typically 10× faster than the full endpoint.
    """
    t0 = time.perf_counter()
    evaluator = CATERYAEvaluator()
    result = await evaluator.evaluate(
        model_output={"predictions": req.predictions},
        ground_truth=req.ground_truth,
        context=req.context,
    )
    elapsed_ms = (time.perf_counter() - t0) * 1000
    return {
        "open_score": result.open_score,
        "grade": result.grade(),
        "pillars": result.pillars.scores,
        "processing_time_ms": round(elapsed_ms, 2),
    }


@app.get("/v3/score/{evaluation_id}", tags=["Evaluation"])
async def get_score(evaluation_id: str):
    """Retrieve a previously computed evaluation by ID."""
    result = _result_store.get(evaluation_id)
    if result is None:
        raise HTTPException(status_code=404, detail=f"Evaluation '{evaluation_id}' not found.")
    return {
        "evaluation_id": evaluation_id,
        "open_score": result.open_score,
        "grade": result.grade(),
        "pillars": result.pillars.scores,
        "golden_triangle": result.golden_triangle.dict(),
        "context": result.context,
    }


@app.get("/v3/metrics", tags=["System"])
async def get_metrics():
    """Return aggregated evaluation metrics."""
    return {
        "evaluation_stats": _metrics.stats(),
        "drift": _history.detect_drift(),
        "total_evaluations": len(_history._records),
    }


@app.get("/v3/history", tags=["System"])
async def get_history(last_n: int = 20):
    """Return recent evaluation history."""
    return {"records": _history.get_trend(last_n=last_n)}


# ---------------------------------------------------------------------------
# GraphQL (Strawberry)
# ---------------------------------------------------------------------------

def _setup_graphql() -> None:
    """Attach a GraphQL route if strawberry is installed."""
    try:
        import strawberry
        from strawberry.fastapi import GraphQLRouter

        @strawberry.type
        class PillarScores:
            bias_fairness: float
            interpretability: float
            robustness: float
            transparency: float

        @strawberry.type
        class EvaluationResult:
            open_score: float
            grade: str
            context: str

        @strawberry.type
        class Query:
            @strawberry.field
            def health(self) -> str:
                return "CATERYA Framework v3.0 — healthy"

        @strawberry.type
        class Mutation:
            @strawberry.mutation
            async def evaluate(
                self,
                predictions: List[int],
                ground_truth: List[int],
                context: str = "general",
            ) -> EvaluationResult:
                evaluator = CATERYAEvaluator()
                result = await evaluator.evaluate(
                    model_output={"predictions": predictions},
                    ground_truth=ground_truth,
                    context=context,
                )
                return EvaluationResult(
                    open_score=result.open_score,
                    grade=result.grade(),
                    context=result.context,
                )

        schema = strawberry.Schema(query=Query, mutation=Mutation)
        graphql_router = GraphQLRouter(schema)
        app.include_router(graphql_router, prefix="/graphql")

    except ImportError:
        pass  # GraphQL is optional


_setup_graphql()


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

def serve(host: str = "0.0.0.0", port: int = 8000, reload: bool = False) -> None:
    """Start the CATERYA API server."""
    try:
        import uvicorn
        uvicorn.run("caterya.api.app:app", host=host, port=port, reload=reload)
    except ImportError as e:
        raise ImportError("Install uvicorn: pip install uvicorn") from e
