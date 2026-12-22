# RAIN delivery plan

## Project scope

RAIN (Road Accident Risk Intelligence Network) will provide an explainable, stateless road-segment risk screening API. The initial implementation will use a documented deterministic heuristic because the repository contains no training data, validated statistical model, or calibration evidence. Its score is a prioritization index, not an estimated crash probability and not a substitute for engineering judgement, emergency response, or an official road-safety assessment.

## Definition of done

- [ ] A documented domain model accepts validated road and traffic conditions.
- [ ] A deterministic risk engine returns a bounded 0–100 index, risk band, contributing factors, assumptions, and practical recommendations.
- [ ] A versioned HTTP API supports health, model metadata, single-segment assessment, and bounded batch assessment.
- [ ] Invalid, missing, unknown, and out-of-range input is rejected with useful validation responses.
- [ ] Automated tests cover score boundaries, factor contributions, defaults, validation, API behavior, and batch limits.
- [ ] Runtime dependencies are minimal and bounded; no credentials or secrets are committed.
- [ ] A container image runs as a non-root user and has a health check.
- [ ] CI checks formatting/lint, tests, and Python compilation on supported Python versions.
- [ ] README, architecture, scoring methodology, configuration, deployment, troubleshooting, changelog, environment example, and ignore rules are complete.
- [ ] A clean working tree can be installed, tested, and started by following only the README.
- [ ] GitHub Actions reports success for the final commit.
- [ ] A release tag is created if the connected GitHub capabilities permit it.

## Prioritized milestones

### P0 — Preserve and understand
- Record the original commit and preserve it before editing.
- Inventory files, commit history, issues, pull requests, workflows, and repository permissions.
- Run the existing application and tests to establish a baseline.

### P1 — Core risk intelligence
- Implement typed request/response models and explicit defaults.
- Implement transparent, deterministic risk contributions and recommendations.
- Expose health, metadata, single-assessment, and batch API endpoints.

### P2 — Reliability and verification
- Add focused unit and API tests, including invalid input and score bounds.
- Add consistent error handling and safe operational defaults.
- Run tests and compilation locally; review changes for secrets and regressions.

### P3 — Delivery engineering
- Add project metadata, lint/test configuration, Dockerfile, and CI workflow.
- Keep the service stateless and avoid introducing database, external API, or paid-service requirements.

### P4 — Documentation and release
- Complete user/developer documentation and changelog.
- Rebuild the working tree from the committed repository contents and repeat README instructions.
- Verify CI and publish a release tag where supported.

## Constraints and decisions

- Supported runtime: Python 3.11–3.13.
- The service will not claim predictive accuracy without independently validated data.
- Missing optional observations use explicit defaults and are reported as assumptions.
- Batch requests are bounded to prevent unbounded in-memory work.
- No user data is persisted by the service.
- Deployment is container-ready; no public hosting target or deployment credentials are present in the initial repository.
