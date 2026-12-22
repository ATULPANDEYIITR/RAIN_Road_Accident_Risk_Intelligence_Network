import pytest

from rain_risk.engine import MODEL_VERSION, assess_segment, classify_risk_score
from rain_risk.models import RiskBand, RoadSegmentInput


def test_default_assessment_is_low_and_reports_assumptions() -> None:
    result = assess_segment(RoadSegmentInput(speed_limit_kmh=50, observed_speed_kmh=50))

    assert result.risk_score == 14
    assert result.risk_band is RiskBand.LOW
    assert result.model_version == MODEL_VERSION
    assert len(result.assumptions) == 10
    assert any("traffic volume" in assumption for assumption in result.assumptions)
    assert result.disclaimer.startswith("This is an uncalibrated screening index")


def test_speeding_contributes_points_and_recommendation() -> None:
    result = assess_segment(
        RoadSegmentInput(speed_limit_kmh=50, observed_speed_kmh=70, traffic_volume_vph=0)
    )

    speeding = next(item for item in result.score_components if item.factor == "speeding")
    assert speeding.points == 30
    assert any("speed-management" in action for action in result.recommendations)


def test_low_visibility_and_ice_increase_score() -> None:
    result = assess_segment(
        RoadSegmentInput(
            speed_limit_kmh=50,
            observed_speed_kmh=45,
            visibility_m=20,
            road_surface="snow_ice",
            traffic_volume_vph=0,
        )
    )

    contributions = {item.factor: item.points for item in result.score_components}
    assert contributions["visibility"] == 20
    assert contributions["road_surface"] == 18
    assert result.risk_score > 10


def test_score_is_capped_at_one_hundred() -> None:
    result = assess_segment(
        RoadSegmentInput(
            speed_limit_kmh=20,
            observed_speed_kmh=250,
            traffic_volume_vph=20000,
            visibility_m=0,
            rainfall_mm_per_hour=100,
            road_surface="snow_ice",
            lighting="unlit",
            road_type="rural",
            junction_density_per_km=100,
            reported_crashes_last_12_months=1000,
            time_of_day="night",
            vulnerable_road_users_present=True,
        )
    )

    assert result.risk_score == 100
    assert result.risk_band is RiskBand.CRITICAL
    assert any("on-site road-safety review" in action for action in result.recommendations)


@pytest.mark.parametrize(
    ("score", "expected"),
    [
        (0, RiskBand.LOW),
        (24, RiskBand.LOW),
        (25, RiskBand.MODERATE),
        (44, RiskBand.MODERATE),
        (45, RiskBand.HIGH),
        (64, RiskBand.HIGH),
        (65, RiskBand.CRITICAL),
        (100, RiskBand.CRITICAL),
    ],
)
def test_risk_band_boundaries(score: int, expected: RiskBand) -> None:
    assert classify_risk_score(score) is expected


def test_risk_band_rejects_scores_outside_range() -> None:
    with pytest.raises(ValueError, match="between 0 and 100"):
        classify_risk_score(101)
