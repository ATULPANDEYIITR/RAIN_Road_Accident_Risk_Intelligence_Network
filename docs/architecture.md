# Architecture

## Overview

RAIN is a stateless Python service. It accepts road-segment observations, validates them with Pydantic models, passes the validated model to a deterministic scoring engine, and returns an explainable assessment. No database, external data provider, message queue, or persistent storage is used.

```text
HTTP client
    |
    v
FastAPI routes (/api/v1)
    |
    v
Pydantic request validation
    |
    v
Rule-based scoring engine
    |
    +--> score and risk band
    +--> factor explanations
    +--> omitted-field assumptions
    +--> practical review recommendations
    |
    v
Pydantic response model -> JSON response
```

## Package layout

| Path | Responsibility |
|---|---|
| `src/rain_risk/models.py` | Input enums, validation constraints, and response schemas |
| `src/rain_risk/engine.py` | Pure scoring logic, risk bands, assumptions, recommendations |
| `src/rain_risk/api.py` | FastAPI application and HTTP endpoints |
| `src/rain_risk/server.py` | Environment-configured Uvicorn entry point |
| `src/rain_risk/cli.py` | Reproducible sample assessment |
| `tests/` | Engine, API, validation, and CLI tests |
| `docs/` | Architecture and methodology documentation |

## Runtime boundaries

- The API is stateless and does not save submitted road or incident data.
- Batch requests contain at most 100 segments to bound per-request work.
- Request validation rejects unknown fields and out-of-range values before scoring.
- The API returns a 422 response without echoing submitted input values.
- Logging records only the completion event and resulting risk band.
- Local server defaults bind to loopback. Container deployment explicitly binds to all container interfaces and publishes a host port.

## Extension path

A future data-based version may add a data-ingestion boundary, feature-quality checks, an independently validated model artifact, model/version governance, and drift monitoring. Such work must not silently change the meaning of this heuristic score. A statistical model should use a separate model identifier and should document dataset provenance, exposure definitions, calibration, subgroup performance, and the limits of intended use before operational deployment.
