# Changelog

Notable changes to RAIN are recorded here.

## Unreleased

- Added a responsive RAIN browser dashboard at `/app` with a dark cyan/lime visual system, accessible navigation, assessment form, portfolio lab, and operations view.
- Added live API-backed assessments, portfolio CSV import/export, interactive risk charts, recent session activity, health checks, search, filtering, sorting, and session clearing.
- Packaged static UI assets with the Python distribution and expanded CI checks for JavaScript syntax, wheel contents, and container-served dashboard assets.

- Added bounded portfolio analytics for score statistics, risk-band distribution, factor contributions, and optional-field completeness.
- Added request ID validation/generation, latency and status logging, conservative security headers, and readiness/liveness probes.
- Expanded validation, analytics, API, and observability regression coverage.
- Added coverage enforcement, installed-dependency vulnerability auditing, Dependabot configuration, and container runtime smoke testing to CI.
- Added analytics, operations, and model-governance documentation.

## 0.1.0 - 2026-12-22

- Replaced the initialization placeholder with an explainable, stateless FastAPI road-risk screening service.
- Added deterministic scoring, factor explanations, risk bands, surfaced input defaults, and review recommendations.
- Added health, model-information, single-assessment, and bounded batch endpoints.
- Added validation for input ranges, enums, unknown fields, control characters, and non-finite numbers.
- Added engine, API, validation, and CLI tests.
- Added Python packaging, development tools, Docker, Compose, and GitHub Actions CI configuration.
- Added project, architecture, and scoring documentation.

## 0.0.1 - 2026-09-15

- Initial repository scaffold.
