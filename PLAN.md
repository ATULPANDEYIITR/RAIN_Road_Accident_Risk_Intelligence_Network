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
- [x] A fresh GitHub Actions checkout completed all verification jobs successfully on commit `3751cc3cdae20790ded7154f30bc54d0435dda9d` (run #7).
- [ ] A backup/release Git tag is created when the connected GitHub capabilities permit it.
- [ ] A hosted live URL is available when an authorised deployment target and credentials exist.

## Prioritised milestones

### P0 — Preserve and understand
- [x] Record the original commit and preserve it before editing.
- [x] Inventory files, commit history, issues, pull requests, workflows, and repository permissions.
- [x] Run the existing application and tests to establish a baseline.

### P1 — Core risk intelligence
- [x] Implement typed request/response models and explicit defaults.
- [x] Implement transparent, deterministic risk contributions and recommendations.
- [x] Expose health, metadata, single-assessment, and batch API endpoints.

### P2 — Reliability and verification
- [x] Add focused unit and API tests, including invalid input and score bounds.
- [x] Add consistent validation handling and safe logging defaults.
- [x] Run tests, compilation, package installation, and application smoke tests locally.

### P3 — Delivery engineering
- [x] Add project metadata, lint/test CI, Dockerfile, and Compose configuration.
- [x] Keep the service stateless and avoid database, external API, or paid-service requirements.
- [x] Bind the default Compose host port to loopback to avoid accidental public exposure.

### P4 — Documentation and release
- [x] Complete user/developer documentation and changelog.
- [x] Rebuild the application in a clean local working directory from the committed source content and run README setup commands.
- [x] Verify remote CI; tag publication remains blocked by the connected GitHub capabilities.

## Constraints and decisions

- Supported runtime: Python 3.11–3.13.
- The service will not claim predictive accuracy without independently validated data.
- Missing optional observations use explicit defaults and are reported as assumptions.
- Batch requests are bounded to 100 segments.
- No user data is persisted by the service.
- Deployment is container-ready; no public hosting target or deployment credentials were present in the initial repository.
- The GitHub connection used for this task exposes no tag-creation action. The original commit is preserved by the `backup-before-agent` branch instead.
- Direct Git clone from the execution container is blocked by DNS/network resolution. The source was reconstructed from authenticated GitHub reads for local tests; GitHub Actions provides an independent remote checkout/build.
