# Scoring methodology

## Intended meaning

RAIN currently computes an explainable, deterministic **screening index** for prioritising road segments for further review. It does not estimate a probability of a crash, predict a crash count, certify road safety, or replace an official road-safety assessment. The weights below are initial assumptions and have not been calibrated against a road authority's data.

## Formula

The unbounded score is the sum of the baseline and positive contributions below. The returned score is `min(unbounded score, 100)`.

| Factor | Contribution |
|---|---|
| Baseline | 8 points for every segment |
| Speeding | `min(round(1.5 × max(observed speed − speed limit, 0)), 30)` |
| Traffic volume | 0 for up to 300; 4 for 301–1,000; 8 for 1,001–3,000; 12 for 3,001–6,000; 16 above 6,000 vehicles/hour |
| Visibility | 20 below 50 m; 15 for 50–99 m; 10 for 100–299 m; 5 for 300–999 m; 0 at 1,000 m or more |
| Rainfall | 12 above 50 mm/hour; 8 above 20; 4 above 2; otherwise 0 |
| Surface | Dry 0; wet 5; standing water 14; snow/ice 18; loose gravel 8 |
| Lighting | Daylight 0; street-lit 2; poorly lit 7; unlit 10 |
| Road type | Motorway 2; arterial 4; collector 3; local 2; rural 5 |
| Junction density | `min(round(2 × junctions per km), 10)` |
| Reported crash history | `min(2 × reported crashes in the previous 12 months, 15)` |
| Time of day | Day 0; dawn/dusk 4; night 6 |
| Vulnerable road users | 5 when pedestrians or cyclists are reported present; otherwise 0 |

Only positive contributions are included in `score_components`, apart from the baseline. The final score is capped at 100 even when the displayed factor points sum to more than 100.

## Risk bands

| Score | Band |
|---:|---|
| 0–24 | Low |
| 25–44 | Moderate |
| 45–64 | High |
| 65–100 | Critical |

Bands are prioritisation labels only. They are not calibrated event frequencies or probabilities.

## Defaults and data completeness

The required fields are the posted speed limit and observed speed. Omitted optional observations use the following defaults: traffic volume 1,000 vehicles/hour; visibility 10,000 metres; rainfall 0 mm/hour; dry surface; daylight; local road; zero junctions per kilometre; zero reported crashes in 12 months; daytime; and no vulnerable road users reported. Each omitted field is listed in `assumptions` in the result.

Defaults do not establish that a condition is safe or actually present. Missing observations should be collected before using the score to prioritise real-world interventions.

## Recommendations

Recommendations are rule-triggered prompts for human review. They cover speed management, high-volume traffic, limited visibility, wet or hazardous surfaces, lighting, junction conflicts, recent crash history, vulnerable road users, and Critical-band on-site review. They are not engineering instructions and do not replace a site-specific audit.

## Validation required before operational use

A production predictive system would require, at minimum:

1. A documented target outcome, observation window, and road-segment exposure denominator.
2. Representative, quality-controlled crash and road-condition data with geographic and temporal splits.
3. Independent validation, calibration, confidence intervals, subgroup and fairness analysis, and drift monitoring.
4. A comparison against simple baselines and a documented threshold-selection process.
5. Approval by the road authority and qualified safety professionals for the specific intended use.

Until those steps are completed, retain the `not_calibrated` model status returned by the model-information endpoint.
