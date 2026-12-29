# RAIN dashboard guide

## Open the dashboard

Start RAIN with the normal API command:

```bash
rain-serve
```

Open `http://127.0.0.1:8000/app`. The dashboard is served by FastAPI and uses the same origin as the API. It does not need a separate frontend server, Node package installation, database, or charting CDN.

## Workspace views

### Overview

The overview shows metrics from the current browser session: assessment count, average score, High/Critical count, and optional-observation completeness. A risk-band distribution and recent assessment list update as assessments are completed.

The empty state is intentional. RAIN does not manufacture road records or show seeded sample metrics as real data.

### Assess a road

The assessment form collects the two required speed values and optional segment, traffic, visibility, rainfall, surface, lighting, road-type, junction, crash-history, time-of-day, and vulnerable-road-user observations.

Optional fields start at “Use engine default”. Leaving them empty omits them from the API request so the engine can report which assumptions it applied. An explicit value equal to an engine default is treated as an observation supplied by the operator.

The result view presents the returned score, risk band, positive factor contributions, recommendations, and assumptions. The assessment JSON can be downloaded from the result panel.

### Portfolio lab

The portfolio lab accepts a CSV file (up to 1 MB) or pasted CSV text. It accepts 1–100 segment rows. A header row is required and must include:

- `speed_limit_kmh`
- `observed_speed_kmh`

Supported optional columns are:

```text
segment_id
traffic_volume_vph
visibility_m
rainfall_mm_per_hour
road_surface
lighting
road_type
junction_density_per_km
reported_crashes_last_12_months
time_of_day
vulnerable_road_users_present
```

The CSV parser supports quoted cells and escaped quote characters. Numeric values are sent as JSON numbers; boolean values must be `true` or `false`. The API remains authoritative for domain ranges and enum validation.

The dashboard calls the existing batch assessment endpoint and portfolio summary endpoint. It displays aggregate metrics, band distribution, factor totals, and per-segment results. The table can be searched, filtered by risk band, and sorted by score or segment identifier. The complete batch and summary response is available as a JSON download.

The dashboard submits the CSV to the API only when the operator selects “Analyse portfolio”. It does not upload the file on selection or drag-and-drop.

### System health

The system-health view reads:

- `GET /health/live`
- `GET /health/ready`
- `GET /api/v1/model-info`

It displays the returned model version, method, score range, and calibration status. A green status means the probed endpoints responded; it is not a statement that the scoring heuristic has been empirically validated.

## Session and privacy behaviour

Assessment history and portfolio results are held in JavaScript memory while the dashboard page remains open. They are not written to local storage, cookies, IndexedDB, or a server database. Reloading the page clears this in-memory session. The “Clear session” control clears the dashboard's in-memory assessment and portfolio outputs.

The CSV text remains in the textarea until cleared or the page is reloaded. Selecting a file only reads it locally into that textarea; the API receives its contents only after the operator submits portfolio analysis. The app does not log the request body.

Use segment references that do not contain personal, vehicle-registration, or other directly identifying information.

## Accessibility and responsive behaviour

The dashboard uses semantic sections, labelled controls, keyboard-focus indicators, screen-reader status announcements, responsive layouts, and a reduced-motion mode. Navigation is available by keyboard and adapts to a collapsible mobile sidebar. Charts are accompanied by labelled values and summary metrics.

## Known limits

- The dashboard visualises the current browser session or current submitted portfolio; it does not provide historical time-series analytics.
- The service remains stateless. There are no accounts, saved projects, shared workspaces, or multi-user access controls.
- The heuristic score is an uncalibrated prioritisation index, not a crash probability.
- Authentication, authorisation, TLS termination, and rate limiting must be supplied by an approved gateway before external deployment.
