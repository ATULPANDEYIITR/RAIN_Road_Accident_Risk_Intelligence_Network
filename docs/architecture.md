# Architecture

## Overview

RAIN is a stateless Python service. It accepts road-segment observations, validates them with Pydantic models, passes the validated model to a deterministic scoring engine, and returns an explainable assessment. For bounded groups, a separate analytics service aggregates the individual results without changing the scoring logic. No database, external data provider, message queue, or persistent storage is used.

```text
HTTP client
    |
    v
Request observability middleware
  - request ID validation/generation
  - duration and status logging
  - response security headers
    |
    v
FastAPI routes (/api/v1)
    |
    +--> Pydantic request validation
    |        |
    |        v
    |    Rule-based scoring engine
    |        |
    |        +--> score and risk band
    |        +--> factor explanations
    |        +--> omitted-field assumptions
    |        +--> practical review recommendations
    |
    +--> Portfolio analytics service (summary route)
             |
             +--> score distribution/statistics
             +--> factor contribution totals
             +--> observation completeness
    |
    v
Pydantic response model -> JSON response
```

## Package layout

| Path | Responsibility |
|---|---|
| `src/rain_risk/models.py` | Input enums, validation constraints, and response schemas |
| `src/rain_risk/engine.py` | Pure scoring logic, risk bands, assumptions, recommendations |
| `src/rain_risk/analytics.py` | Portfolio statistics, risk distribution, factor aggregation, data completeness |
| `src/rain_risk/observability.py` | Request ID validation/generation and response security headers |
| `src/rain_risk/api.py` | FastAPI application, middleware, health probes, and HTTP endpoints |
| `src/rain_risk/server.py` | Environment-configured Uvicorn entry point |
| `src/rain_risk/cli.py` | Reproducible sample assessment |
| `tests/` | Engine, analytics, API, validation, observability, and CLI tests |
| `docs/` | Architecture, scoring methodology, analytics, operations, and governance |

## API surface

- `GET /health` and `GET /health/live`: backwards-compatible and explicit liveness checks.
- `GET /health/ready`: process readiness for the stateless scoring engine.
- `GET /api/v1/model-info`: heuristic version and score semantics.
- `POST /api/v1/risk-assessments`: one road segment.
- `POST /api/v1/risk-assessments/batch`: 1–100 road segments.
- `POST /api/v1/risk-assessments/summary`: portfolio statistics for the same bounded input schema.

## Runtime boundaries

- The API is stateless and does not save submitted road or incident data.
- Batch and summary requests contain at most 100 segments to bound per-request work.
- Portfolio analytics aggregate the returned heuristic values; they do not calibrate, normalise, or change individual scores.
- Request validation rejects unknown fields and out-of-range values before scoring.
- The API returns a 422 response without echoing submitted input values.
- HTTP logs include a validated request ID, method, route template, status, and duration, but not request bodies or query strings.
- Response headers discourage content sniffing, framing, referrer leakage, and caching.
- Local server defaults bind to loopback. Container deployment explicitly binds to all container interfaces and publishes a host port on loopback.

## Extension path

A future data-based version may add a data-ingestion boundary, feature-quality checks, an independently validated model artifact, model/version governance, and drift monitoring. Such work must not silently change the meaning of this heuristic score. A statistical model should use a separate model identifier and should document dataset provenance, exposure definitions, calibration, subgroup performance, and the limits of intended use before operational deployment.
