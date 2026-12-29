"""Tests for RAIN portfolio analytics."""

import pytest

from rain_risk.analytics import summarize_portfolio
from rain_risk.engine import assess_segment
from rain_risk.models import RiskBand, RoadSegmentInput


def test_portfolio_summary_reports_scores_bands_and_completeness() -> None:
    defaulted = RoadSegmentInput(speed_limit_kmh=50, observed_speed_kmh=50)
    observed = RoadSegmentInput(
        speed_limit_kmh=50,
        observed_speed_kmh=70,
        traffic_volume_vph=5000,
        visibility_m=200,
        rainfall_mm_per_hour=5,
        road_surface="wet",
        lighting="unlit",
        road_type="arterial",
        junction_density_per_km=2.5,
        reported_crashes_last_12_months=3,
        time_of_day="night",
        vulnerable_road_users_present=True,
    )
    segments = [defaulted, observed]
    assessments = [assess_segment(segment) for segment in segments]

    summary = summarize_portfolio(segments, assessments)

    assert summary.assessment_count == 2
    assert summary.minimum_score == 14
    assert summary.median_score == 57.0
    assert summary.mean_score == 57.0
    assert summary.maximum_score == 100
    assert summary.risk_band_counts.low == 1
    assert summary.risk_band_counts.critical == 1
    assert summary.risk_band_counts.moderate == 0
    assert summary.risk_band_counts.high == 0
    assert summary.high_or_critical_count == 1
    assert summary.high_or_critical_percentage == 50.0
    assert summary.possible_optional_observations == 20
    assert summary.observed_optional_observations == 10
    assert summary.observation_completeness_percentage == 50.0
    assert summary.defaulted_fields["traffic_volume_vph"] == 1


def test_factor_contributions_are_ranked_by_total_points() -> None:
    segments = [
        RoadSegmentInput(speed_limit_kmh=50, observed_speed_kmh=80, traffic_volume_vph=5000),
        RoadSegmentInput(speed_limit_kmh=50, observed_speed_kmh=80, traffic_volume_vph=5000),
    ]
    summary = summarize_portfolio(segments, [assess_segment(item) for item in segments])

    assert summary.factor_contributions[0].factor == "speeding"
    assert summary.factor_contributions[0].total_points == 60
    assert summary.factor_contributions[0].occurrence_count == 2


@pytest.mark.parametrize(
    ("segments", "assessments"),
    [
        ([], []),
        ([RoadSegmentInput(speed_limit_kmh=50, observed_speed_kmh=50)], []),
    ],
)
def test_summary_rejects_empty_or_mismatched_inputs(segments, assessments) -> None:
    with pytest.raises(ValueError, match="same non-zero length"):
        summarize_portfolio(segments, assessments)


def test_summary_rejects_more_than_one_hundred_assessments() -> None:
    segments = [RoadSegmentInput(speed_limit_kmh=50, observed_speed_kmh=50) for _ in range(101)]
    results = [assess_segment(segment) for segment in segments]

    with pytest.raises(ValueError, match="limited to 100"):
        summarize_portfolio(segments, results)


def test_explicitly_supplied_default_counts_as_observed() -> None:
    segment = RoadSegmentInput(
        speed_limit_kmh=50,
        observed_speed_kmh=50,
        traffic_volume_vph=1000,
    )
    summary = summarize_portfolio([segment], [assess_segment(segment)])

    assert summary.observed_optional_observations == 1
    assert summary.possible_optional_observations == 10
    assert summary.observation_completeness_percentage == 10.0
    assert "traffic_volume_vph" not in summary.defaulted_fields
