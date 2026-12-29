"""Portfolio-level analytics for bounded groups of RAIN assessments."""

from collections import Counter
from statistics import mean, median
from collections.abc import Sequence

from rain_risk.models import (
    FactorContributionSummary,
    RiskAssessment,
    RiskBand,
    RiskBandCounts,
    RiskPortfolioSummary,
    RoadSegmentInput,
)

OPTIONAL_OBSERVATION_FIELDS = (
    "traffic_volume_vph",
    "visibility_m",
    "rainfall_mm_per_hour",
    "road_surface",
    "lighting",
    "road_type",
    "junction_density_per_km",
    "reported_crashes_last_12_months",
    "time_of_day",
    "vulnerable_road_users_present",
)


def summarize_portfolio(
    segments: Sequence[RoadSegmentInput],
    assessments: Sequence[RiskAssessment],
) -> RiskPortfolioSummary:
    """Aggregate individual assessments without changing the underlying score.

    The function requires one assessment per input segment. Missing optional
    observations are counted from Pydantic's supplied-field metadata rather
    than inferred from their default values.
    """
    if not segments or len(segments) != len(assessments):
        raise ValueError("segments and assessments must have the same non-zero length")
    if len(segments) > 100:
        raise ValueError("portfolio summaries are limited to 100 assessments")

    scores = [result.risk_score for result in assessments]
    band_counts = Counter(result.risk_band.value for result in assessments)
    factor_totals: Counter[str] = Counter()
    factor_occurrences: Counter[str] = Counter()

    for result in assessments:
        seen_in_assessment: set[str] = set()
        for component in result.score_components:
            factor_totals[component.factor] += component.points
            if component.factor not in seen_in_assessment:
                factor_occurrences[component.factor] += 1
                seen_in_assessment.add(component.factor)

    defaulted_fields = Counter(
        field
        for segment in segments
        for field in OPTIONAL_OBSERVATION_FIELDS
        if field not in segment.model_fields_set
    )
    possible_observations = len(segments) * len(OPTIONAL_OBSERVATION_FIELDS)
    observed_observations = possible_observations - sum(defaulted_fields.values())
    elevated_count = band_counts[RiskBand.HIGH.value] + band_counts[RiskBand.CRITICAL.value]

    factors = [
        FactorContributionSummary(
            factor=factor,
            occurrence_count=factor_occurrences[factor],
            total_points=points,
        )
        for factor, points in sorted(
            factor_totals.items(),
            key=lambda item: (-item[1], item[0]),
        )
    ]

    return RiskPortfolioSummary(
        assessment_count=len(assessments),
        minimum_score=min(scores),
        median_score=round(float(median(scores)), 2),
        mean_score=round(mean(scores), 2),
        maximum_score=max(scores),
        risk_band_counts=RiskBandCounts(
            low=band_counts[RiskBand.LOW.value],
            moderate=band_counts[RiskBand.MODERATE.value],
            high=band_counts[RiskBand.HIGH.value],
            critical=band_counts[RiskBand.CRITICAL.value],
        ),
        high_or_critical_count=elevated_count,
        high_or_critical_percentage=round(elevated_count / len(assessments) * 100, 2),
        observed_optional_observations=observed_observations,
        possible_optional_observations=possible_observations,
        observation_completeness_percentage=round(
            observed_observations / possible_observations * 100, 2
        ),
        defaulted_fields=dict(sorted(defaulted_fields.items())),
        factor_contributions=factors,
    )
