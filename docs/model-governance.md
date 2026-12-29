# Model and scoring governance

## Current model status

RAIN uses the deterministic screening heuristic identified by `MODEL_VERSION`. Its 0–100 result is a prioritisation index. It is not a crash probability, predicted crash count, causal estimate, safety certification, or operational directive.

The weights are engineering assumptions. The repository does not contain a representative labelled crash dataset, exposure-adjusted target, fitted statistical model, or calibration study. The API therefore reports `calibration_status: not_calibrated`.

## Change control

Any change to score weights, factor definitions, defaults, risk-band thresholds, or score caps must include:

1. A written rationale and the intended user decision the change supports.
2. A before/after analysis over a versioned, documented evaluation dataset.
3. Tests for each changed factor, boundary, missing-data behaviour, and total-score cap.
4. A compatibility review for API consumers and dashboard interpretations.
5. A model-version increment and a changelog entry.
6. Independent review by the designated road-safety and data-governance owners before operational release.

Do not silently reinterpret historical scores after changing the heuristic. Store the model version with any externally retained assessment record.

## Requirements for a predictive model

A future trained model must have a separate model identifier and a separately documented pipeline. Before operational use, its owners must define:

- Outcome definition, prediction horizon, observation unit, and road-segment exposure denominator.
- Dataset provenance, collection period, geography, data rights, label quality, missingness, and known selection effects.
- Time-based and geographic holdouts that avoid leakage between nearby or repeated observations.
- Comparisons against simple baselines, calibration analysis, uncertainty intervals, subgroup performance, and error-cost analysis.
- Drift monitoring, retraining triggers, rollback criteria, model cards, approval owners, and versioned artifacts.
- Human oversight, contestability, intended-use restrictions, and incident escalation.

## Safety and fairness

Aggregate performance is not sufficient. Evaluate whether measurement gaps, reporting rates, road class, location, time, and vulnerable-road-user coverage produce uneven errors or systematically divert attention and resources.

No RAIN score should independently trigger enforcement, road closure, emergency-response dispatch, or engineering certification. Qualified local professionals and the responsible authority must own those decisions.
