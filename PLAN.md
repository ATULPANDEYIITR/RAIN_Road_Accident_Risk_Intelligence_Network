# RAIN delivery plan

## Project scope

RAIN (Road Accident Risk Intelligence Network) provides an explainable, stateless road-segment risk screening API. The initial implementation uses a documented deterministic heuristic because the repository contains no training data, validated statistical model, or calibration evidence. Its score is a prioritisation index, not an estimated crash probability and not a substitute for engineering judgement, emergency response, or an official road-safety assessment.

## Definition of done

- [x] A documented domain model accepts validated road and traffic conditions.
- [x] A deterministic risk engine returns a bounded 0–100 index, risk band, contributing factors, assumptions, and practical recommendations.
- [x] A versioned HTTP API supports health, model metadata, single-segment assessment, and bounded batch assessment.
- [x] Invalid, missing, unknown, and out-of-range input is handled with explicit defaults or useful validation responses.
- [x] Automated tests cover score boundaries, factor contributions, defaults, validation, API behaviour, and batch limits.
- [x] Runtime dependencies are minimal and bounded; no credentials or secrets are committed.
- [x] A container image is configured to run as a non-root user with a health check.
- [x] CI lints, checks formatting, tests, compiles, builds a wheel, and builds/validates the container.
- [x] README, architecture, scoring methodology, configuration, deployment, changelog, and troubleshooting documentation are complete.
- [x] The app installs, tests, and starts locally using the documented commands.
- [x] A fresh GitHub Actions checkout completed all original verification jobs successfully on commit `855298bdc2230de3b34debfa41c00cf32ce45d75` (run #8).
- [x] The new development branch passed its expanded coverage, dependency-audit, and container smoke-test workflow on CI run #11 (Python 3.11–3.13; 38 tests and 97.18% coverage per matrix job).
- [ ] A backup/release Git tag is created when the connected GitHub capabilities permit it.
- [ ] A hosted live URL is available when an authorised deployment target and credentials exist.

## Prioritised milestones

### P0 — Preserve and understand
- [x] Record the original commit and preserve it before editing.
- [x] Inventory files, commit history, issues, pull requests, workflows, and repository permissions.
- [x] Inspect source modules, test coverage, packaging, Docker, CI, and documentation before development.

### P1 — Core risk intelligence
- [x] Implement typed domain models and deterministic explainable scoring.
- [x] Expose health, metadata, single-assessment, and bounded batch endpoints.
- [x] Add portfolio-level descriptive statistics, band distribution, factor aggregation, and data-completeness reporting.

### P2 — Reliability and verification
- [x] Add request correlation IDs, request latency/status logging, and safe response headers.
- [x] Add separate liveness and readiness probes while retaining the legacy health route.
- [x] Add regression tests for analytics, malformed request IDs, headers, and validation-error privacy.
- [ ] Verify the new coverage gate, dependency audit, and all Python runtime versions in GitHub Actions.

### P3 — Delivery engineering
- [x] Preserve the existing Docker and Compose model.
- [x] Extend CI with test coverage, dependency auditing, and container runtime smoke testing.
- [x] Add Dependabot configuration for Python dependencies and GitHub Actions.
- [x] Verify the branch's complete CI workflow before declaring the milestone done (run #11 passed all five jobs).

### P4 — Documentation and governance
- [x] Document portfolio metric definitions and interpretation limits.
- [x] Add operations, probes, request tracing, and deployment guidance.
- [x] Add explicit scoring/model change-control requirements.
- [x] Review the final branch diff and remote CI evidence before creating PR #1 (open, unmerged).

## Constraints and decisions

- Supported runtime: Python 3.11–3.13.
- The service remains stateless and has no database or external runtime dependency.
- Portfolio analytics summarize individual heuristic results; they do not calibrate or alter the scores.
- Missing optional observations remain visible in each assessment and in portfolio completeness reporting.
- Batch and summary requests are bounded to 100 segments.
- The service adds diagnostic headers but does not implement authentication, authorisation, rate limiting, or TLS termination. Public deployment requires an approved gateway/reverse proxy and operational controls.
- No public hosting target or deployment credentials are available in the repository context.
- Direct Git clone from the execution container is unavailable; commits are created through the authenticated GitHub Git-data API and must be verified remotely.
