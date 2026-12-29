"""FastAPI application exposing RAIN risk assessments."""

import logging
import os
from pathlib import Path
from time import perf_counter

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from rain_risk import __version__
from rain_risk.analytics import summarize_portfolio
from rain_risk.engine import DISCLAIMER, MODEL_VERSION, assess_segment
from rain_risk.models import (
    BatchAssessmentRequest,
    BatchAssessmentResponse,
    RiskAssessment,
    RiskPortfolioSummary,
    RoadSegmentInput,
)
from rain_risk.observability import apply_security_headers, resolve_request_id

LOG_LEVEL = os.getenv("RAIN_LOG_LEVEL", "INFO").upper()
logging.basicConfig(level=LOG_LEVEL if LOG_LEVEL in logging.getLevelNamesMapping() else "INFO")
logger = logging.getLogger("rain_risk")

STATIC_DIRECTORY = Path(__file__).parent / "static"

app = FastAPI(
    title="RAIN Road Accident Risk Intelligence Network",
    summary="Explainable road-segment risk screening API",
    description=(
        "Returns a transparent, rule-based road-risk screening index. The score is not a "
        "calibrated crash probability or a substitute for qualified local road-safety review."
    ),
    version=__version__,
    docs_url="/docs",
    redoc_url=None,
)

app.mount("/static", StaticFiles(directory=STATIC_DIRECTORY), name="static")


@app.get("/app", include_in_schema=False, tags=["dashboard"])
def dashboard() -> FileResponse:
    """Serve the responsive browser dashboard."""
    return FileResponse(STATIC_DIRECTORY / "index.html")



@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    """Return actionable validation details without echoing raw request values."""
    del request
    details = [
        {key: value for key, value in error.items() if key not in {"input", "ctx"}}
        for error in exc.errors()
    ]
    return JSONResponse(status_code=422, content={"detail": details})


@app.get("/", tags=["service"])
def service_info() -> dict[str, str]:
    return {
        "service": "RAIN Road Accident Risk Intelligence Network",
        "version": __version__,
        "docs": "/docs",
        "health": "/health",
        "app": "/app",
    }


@app.get("/health", tags=["operations"])
@app.get("/health/live", tags=["operations"])
def health() -> dict[str, str]:
    """Liveness probe retained at /health for backwards compatibility."""
    return {"status": "ok"}


@app.get("/health/ready", tags=["operations"])
def readiness() -> dict[str, object]:
    """Readiness probe for the stateless service and its loaded scoring engine."""
    return {"status": "ready", "checks": {"scoring_engine": "available"}}


@app.get("/api/v1/model-info", tags=["risk"])
def model_info() -> dict[str, str]:
    return {
        "model_name": "RAIN explainable screening heuristic",
        "model_version": MODEL_VERSION,
        "approach": "deterministic_rule_based",
        "score_range": "0-100",
        "score_semantics": "prioritisation index; not a crash probability",
        "calibration_status": "not_calibrated",
        "disclaimer": DISCLAIMER,
    }


@app.post("/api/v1/risk-assessments", response_model=RiskAssessment, tags=["risk"])
def create_risk_assessment(segment: RoadSegmentInput) -> RiskAssessment:
    result = assess_segment(segment)
    logger.info("Completed RAIN assessment band=%s", result.risk_band)
    return result


@app.post(
    "/api/v1/risk-assessments/batch",
    response_model=BatchAssessmentResponse,
    tags=["risk"],
)
def create_batch_assessment(request: BatchAssessmentRequest) -> BatchAssessmentResponse:
    results = [assess_segment(segment) for segment in request.assessments]
    logger.info("Completed RAIN batch assessment count=%s", len(results))
    return BatchAssessmentResponse(count=len(results), results=results)


@app.post(
    "/api/v1/risk-assessments/summary",
    response_model=RiskPortfolioSummary,
    tags=["analytics"],
)
def create_portfolio_summary(request: BatchAssessmentRequest) -> RiskPortfolioSummary:
    """Return aggregate risk and observation-quality metrics for up to 100 segments."""
    results = [assess_segment(segment) for segment in request.assessments]
    logger.info("Completed RAIN portfolio summary count=%s", len(results))
    return summarize_portfolio(request.assessments, results)


@app.middleware("http")
async def request_observability(request: Request, call_next):
    """Attach a safe correlation ID and record latency without logging payloads."""
    request_id = resolve_request_id(request.headers.get("X-Request-ID"))
    started_at = perf_counter()
    status_code = 500
    response = None
    try:
        response = await call_next(request)
        status_code = response.status_code
        response.headers["X-Request-ID"] = request_id
        apply_security_headers(response)
        return response
    finally:
        duration_ms = (perf_counter() - started_at) * 1000
        route = request.scope.get("route")
        route_path = getattr(route, "path", "unmatched")
        logger.info(
            "request_completed request_id=%s method=%s route=%s status_code=%s duration_ms=%.2f",
            request_id,
            request.method,
            route_path,
            status_code,
            duration_ms,
        )
