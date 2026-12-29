# RAIN: Road Accident Risk Intelligence Network

RAIN is an explainable, stateless API for screening road-segment conditions and helping teams prioritise further road-safety review. It accepts speed, traffic, visibility, weather, surface, lighting, road context, junction density, recent reported crashes, time-of-day, and vulnerable-road-user observations.

The current engine is a **deterministic heuristic**, not a trained or calibrated machine-learning model. Its 0–100 output is a prioritisation index, not the probability that a crash will occur. Do not use it as the sole basis for enforcement, road closures, emergency response, engineering certification, or public safety decisions.

## Features

- Explainable 0–100 screening index with Low, Moderate, High, and Critical bands.
- Per-factor points and descriptions so assessments can be reviewed.
- Explicit reporting of defaults used when optional observations are omitted.
- Single-road and bounded batch assessment endpoints.
- Portfolio summary analytics: score statistics, risk-band distribution, high/critical share, factor totals, and observation completeness.
- Request correlation IDs, request-duration logging, conservative security response headers, and separate liveness/readiness probes.
- Input range, enum, unknown-field, and non-finite-number validation.
- Stateless operation: assessment inputs and results are not saved by the service.
- Responsive dashboard at `/app` with road assessment, portfolio CSV import/export, live risk visuals, session activity, and system-health checks.
- Python package, command-line example, Docker image, Compose configuration, and GitHub Actions CI with coverage and dependency auditing.

## Requirements

- Python 3.11, 3.12, or 3.13.
- Docker Engine with the Compose plugin only when using the container deployment.

## Installation

Create and activate a virtual environment, then install development dependencies:

```bash
python -m venv .venv
```

Linux/macOS:

```bash
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
```

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
```

For a runtime-only installation, use `python -m pip install -r requirements.txt` instead.

## Run the API

After installation, start the service:

```bash
rain-serve
```

The default address is `http://127.0.0.1:8000`. Open `http://127.0.0.1:8000/app` for the RAIN dashboard or `http://127.0.0.1:8000/docs` for the interactive API schema.

The dashboard is served by the same FastAPI application at `/app`; its CSS, JavaScript and icon are served from `/static`. It requires no separate Node.js build, database, charting CDN, or frontend service. See [docs/dashboard-guide.md](docs/dashboard-guide.md) for the interaction guide.

Configuration is read from environment variables:

| Variable | Default | Purpose |
|---|---|---|
| `RAIN_HOST` | `127.0.0.1` | Interface used by the local ASGI server. Use `0.0.0.0` inside a container. |
| `RAIN_PORT` | `8000` | TCP port, from 1 through 65535. |
| `RAIN_LOG_LEVEL` | `INFO` | Uvicorn and application logging level. |

Copy `.env.example` to `.env` as a starting template for Docker Compose. The Python process does not parse `.env` files itself; export variables in the shell or use Compose's environment-file interpolation.

Windows PowerShell example:

```powershell
$env:RAIN_HOST = "127.0.0.1"
$env:RAIN_PORT = "8000"
$env:RAIN_LOG_LEVEL = "INFO"
rain-serve
```

## API usage

### Health and readiness

```bash
curl http://127.0.0.1:8000/health/live
curl http://127.0.0.1:8000/health/ready
```

The original `/health` route remains available as a backwards-compatible liveness alias. Readiness reports that the stateless scoring engine is loaded; it does not probe any external dependency because none is required.

### Assess one road segment

```bash
curl -X POST http://127.0.0.1:8000/api/v1/risk-assessments \
  -H "Content-Type: application/json" \
  -d '{
    "segment_id": "NH-example-01",
    "speed_limit_kmh": 50,
    "observed_speed_kmh": 64,
    "traffic_volume_vph": 2400,
    "visibility_m": 800,
    "rainfall_mm_per_hour": 4,
    "road_surface": "wet",
    "lighting": "street_lit",
    "road_type": "arterial",
    "junction_density_per_km": 2.5,
    "reported_crashes_last_12_months": 2,
    "time_of_day": "dawn_dusk",
    "vulnerable_road_users_present": true
  }'
```

The response includes `risk_score`, `risk_band`, `model_version`, `score_components`, `assumptions`, `recommendations`, and a usage disclaimer. A score component is returned only when it contributes positive points, except for the baseline component.

### Assess a batch

`POST /api/v1/risk-assessments/batch` accepts an object with an `assessments` array containing 1–100 road-segment inputs. Each item uses the same schema as the single-assessment endpoint. Larger batches are rejected with HTTP 422 and should be split by the caller.

### Summarise a road portfolio

`POST /api/v1/risk-assessments/summary` accepts the same bounded request schema as the batch endpoint. It returns minimum, median, mean and maximum scores; counts for every risk band; the number and percentage of High/Critical assessments; aggregated factor contributions; and per-field default counts.

The completeness metric measures whether optional fields were supplied, not whether their values are accurate or independently verified. The endpoint reuses the existing scoring engine and does not modify any individual score. See [docs/analytics.md](docs/analytics.md) for field definitions and an example.

### Endpoint reference

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/` | Service name, version, and discovery paths |
| `GET` | `/health` | Backwards-compatible liveness check |
| `GET` | `/health/live` | Liveness probe |
| `GET` | `/health/ready` | Scoring-engine readiness probe |
| `GET` | `/api/v1/model-info` | Heuristic version, score semantics, and calibration status |
| `POST` | `/api/v1/risk-assessments` | Assess one road segment |
| `POST` | `/api/v1/risk-assessments/batch` | Assess 1–100 road segments |
| `POST` | `/api/v1/risk-assessments/summary` | Aggregate risk and observation-quality metrics |
| `GET` | `/app` | Responsive interactive RAIN dashboard |
| `GET` | `/static/*` | Dashboard styles, JavaScript and icon assets |
| `GET` | `/docs` | Interactive OpenAPI documentation |

Successfully handled responses include an `X-Request-ID` header. A valid client-supplied ID is propagated; missing or invalid IDs are replaced with a generated UUID.

## Input fields and defaults

Only `speed_limit_kmh` and `observed_speed_kmh` are required. The remaining observation fields have explicit defaults and are listed in the response's `assumptions` array when omitted.

| Field | Default | Accepted range or values |
|---|---|---|
| `segment_id` | `null` | Optional string, 1–80 characters, no control characters |
| `speed_limit_kmh` | Required | Integer 1–160 |
| `observed_speed_kmh` | Required | Number 0–250 |
| `traffic_volume_vph` | `1000` | Integer 0–20,000 |
| `visibility_m` | `10000` | Integer 0–20,000 |
| `rainfall_mm_per_hour` | `0` | Number 0–300 |
| `road_surface` | `dry` | `dry`, `wet`, `standing_water`, `snow_ice`, `loose_gravel` |
| `lighting` | `daylight` | `daylight`, `street_lit`, `poorly_lit`, `unlit` |
| `road_type` | `local` | `motorway`, `arterial`, `collector`, `local`, `rural` |
| `junction_density_per_km` | `0` | Number 0–100 |
| `reported_crashes_last_12_months` | `0` | Integer 0–1,000 |
| `time_of_day` | `day` | `day`, `dawn_dusk`, `night` |
| `vulnerable_road_users_present` | `false` | Boolean |

Unknown fields, invalid enum values, out-of-range values, blank segment identifiers, control characters, and non-finite numeric values are rejected. Validation responses do not echo submitted input values.

## Risk bands and methodology

The index uses a fixed baseline and documented factor contributions. The score bands are Low (0–24), Moderate (25–44), High (45–64), and Critical (65–100). The full contribution rules, defaults, and validation requirements are documented in [docs/scoring-methodology.md](docs/scoring-methodology.md).

These weights are initial engineering assumptions. They have not been fitted to local crash records, adjusted for exposure, independently validated, or calibrated. Before operational use, a road authority must validate data quality, geography/time performance, subgroup impacts, score thresholds, and the intended use.

## Architecture and governance

- [Architecture](docs/architecture.md) describes request flow, modules, and system boundaries.
- [Analytics](docs/analytics.md) explains portfolio metrics and completeness semantics.
- [Operations](docs/operations.md) covers probes, request tracing, logs, headers, and deployment boundaries.
- [Model governance](docs/model-governance.md) defines change control and validation requirements.
- [Dashboard guide](docs/dashboard-guide.md) explains UI workflows, CSV format, filtering, exports and browser-session behaviour.

## Tests and quality checks

Install the development extra, then run:

```bash
pytest --cov=rain_risk --cov-report=term-missing --cov-fail-under=80
ruff check .
ruff format --check .
python -m compileall -q src main.py
python -m build --wheel
pip-audit
```

Run the example assessment without starting the API:

```bash
rain-demo
```

Or:

```bash
python -m rain_risk
```

## Container deployment

Build and run the API locally with Docker Compose:

```bash
cp .env.example .env
docker compose up --build -d
docker compose ps
```

PowerShell equivalent for the copy step:

```powershell
Copy-Item .env.example .env
```

By default, Compose publishes the service only on host loopback at `127.0.0.1:8000`, so it is not directly reachable from other machines. Set `RAIN_PORT` in `.env` to change the host port. The container runs as a non-root user, drops Linux capabilities, uses a read-only root filesystem with a temporary `/tmp`, and includes a health check.

Stop it with:

```bash
docker compose down
```

No cloud hosting provider or paid infrastructure is configured by this repository. Do not expose the API to the public internet without authentication, TLS termination, rate limiting, monitoring, and an operational data-retention policy. See [docs/operations.md](docs/operations.md) before deployment.

## Security and privacy

- Do not place personal, vehicle-registration, or other directly identifying information in `segment_id`.
- The application does not persist request bodies or assessment results.
- Logs contain request ID, HTTP method, route template, status, duration, and assessment completion metadata; request bodies and query strings are not logged.
- Responses include `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`, and `Cache-Control: no-store`.
- No secrets or credentials are required for local operation.
- These headers do not replace authentication, authorisation, TLS, rate limiting, or a reverse proxy. Deploy behind an authenticated gateway before handling restricted operational data.

## Troubleshooting

- **`rain-serve` is not found:** activate the virtual environment and reinstall with `python -m pip install -r requirements-dev.txt`.
- **Port 8000 is already in use:** set `RAIN_PORT` to an unused port before starting the service.
- **HTTP 422:** check field names, enum values, numeric ranges, and the batch limit. The detailed response identifies the invalid field.
- **Docker health check fails:** inspect `docker compose logs rain-api`, confirm that the container is running, and verify that `/health/ready` responds inside the container.
- **Wheel build fails in an offline environment:** install the build-system requirements from an approved package mirror or use the repository's CI environment; do not remove dependency constraints to bypass the failure.

## Project governance

- [PLAN.md](PLAN.md) tracks the delivery definition of done and milestones.
- [PROGRESS.md](PROGRESS.md) records implementation status and blockers.
- [CHANGELOG.md](CHANGELOG.md) records notable project changes.
- [CONTRIBUTING.md](CONTRIBUTING.md) describes the development workflow.
