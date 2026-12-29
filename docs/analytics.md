# Portfolio analytics

## Purpose

The portfolio summary endpoint aggregates a bounded set of individual RAIN assessments. It is intended for planning and triage dashboards that need a consistent view of a submitted group of road segments.

`POST /api/v1/risk-assessments/summary` accepts the same request body as `POST /api/v1/risk-assessments/batch`: an `assessments` array containing 1–100 road-segment inputs.

## Metrics

| Response field | Meaning |
|---|---|
| `assessment_count` | Number of successfully assessed segments. |
| `minimum_score`, `median_score`, `mean_score`, `maximum_score` | Descriptive statistics over the returned, capped 0–100 scores. Mean and median are rounded to two decimal places. |
| `risk_band_counts` | Counts for Low, Moderate, High, and Critical. All four keys are returned, including zero counts. |
| `high_or_critical_count` | Number of assessments in the High or Critical band. |
| `high_or_critical_percentage` | High and Critical count divided by assessment count, expressed as a percentage. |
| `observed_optional_observations` | Number of optional input fields explicitly supplied by the caller. |
| `possible_optional_observations` | Number of optional fields multiplied by assessment count. |
| `observation_completeness_percentage` | Supplied optional fields divided by possible optional fields. |
| `defaulted_fields` | Per-field count of segments where the optional field was omitted and the engine default was applied. |
| `factor_contributions` | Scoring-factor totals across individual results, sorted by total points descending and then factor name. |

There are ten optional road-observation fields in the current input contract. The required speed limit and observed speed are not included in the completeness denominator. `segment_id` is an identifier, not a condition observation, and is not counted.

An explicitly supplied value equal to a default is treated as supplied. Completeness is therefore a field-presence measure only. It does not establish measurement accuracy, source quality, representativeness, freshness, or independent verification.

Factor totals are explanatory aggregates. They are not a new score, and their sum may exceed 100 because each individual score is capped independently after factor contributions are calculated.

## Example request

The following is a schema illustration, not a real road record:

```json
{
  "assessments": [
    {
      "segment_id": "illustrative-segment-a",
      "speed_limit_kmh": 50,
      "observed_speed_kmh": 48
    },
    {
      "segment_id": "illustrative-segment-b",
      "speed_limit_kmh": 60,
      "observed_speed_kmh": 72,
      "traffic_volume_vph": 1800,
      "visibility_m": 500
    }
  ]
}
```

## Operational interpretation

Use the distribution and completeness metrics to decide where additional observations or human review may be needed. Do not interpret the High/Critical share as a predicted crash rate or use aggregate results as a substitute for an independently approved safety assessment.

The service processes each request in memory and returns the summary synchronously. It does not retain segment records, create a historical time series, or combine separate requests.
