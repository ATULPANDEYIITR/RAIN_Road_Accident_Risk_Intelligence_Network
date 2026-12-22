"""Transparent rule-based road-segment screening score."""

from rain_risk.models import (
    Lighting,
    RiskAssessment,
    RiskBand,
    RiskFactor,
    RoadSegmentInput,
    RoadSurface,
    RoadType,
    TimeOfDay,
)

MODEL_VERSION = "heuristic-1.0.0"
BASELINE_POINTS = 8
DISCLAIMER = (
    "This is an uncalibrated screening index for prioritisation. It is not a crash "
    "probability, a safety certification, or a substitute for local engineering review."
)

DEFAULT_LABELS = {
    "traffic_volume_vph": "traffic volume (default: 1,000 vehicles/hour)",
    "visibility_m": "visibility (default: 10,000 metres)",
    "rainfall_mm_per_hour": "rainfall (default: 0 mm/hour)",
    "road_surface": "road surface (default: dry)",
    "lighting": "lighting (default: daylight)",
    "road_type": "road type (default: local road)",
    "junction_density_per_km": "junction density (default: 0 per kilometre)",
    "reported_crashes_last_12_months": "reported crash count (default: 0 in 12 months)",
    "time_of_day": "time of day (default: day)",
    "vulnerable_road_users_present": "vulnerable road users (default: absent)",
}


def classify_risk_score(score: int) -> RiskBand:
    """Map a bounded score to a stable prioritisation band."""
    if not 0 <= score <= 100:
        raise ValueError("score must be between 0 and 100")
    if score < 25:
        return RiskBand.LOW
    if score < 45:
        return RiskBand.MODERATE
    if score < 65:
        return RiskBand.HIGH
    return RiskBand.CRITICAL


def _traffic_points(volume: int) -> tuple[int, str]:
    if volume <= 300:
        return 0, "Traffic volume is at or below 300 vehicles per hour."
    if volume <= 1000:
        return 4, "Traffic volume is 301–1,000 vehicles per hour."
    if volume <= 3000:
        return 8, "Traffic volume is 1,001–3,000 vehicles per hour."
    if volume <= 6000:
        return 12, "Traffic volume is 3,001–6,000 vehicles per hour."
    return 16, "Traffic volume exceeds 6,000 vehicles per hour."


def _visibility_points(distance: int) -> tuple[int, str]:
    if distance < 50:
        return 20, "Visibility is below 50 metres."
    if distance < 100:
        return 15, "Visibility is between 50 and 99 metres."
    if distance < 300:
        return 10, "Visibility is between 100 and 299 metres."
    if distance < 1000:
        return 5, "Visibility is between 300 and 999 metres."
    return 0, "Visibility is at least 1,000 metres."


def _rainfall_points(rate: float) -> tuple[int, str]:
    if rate > 50:
        return 12, "Rainfall exceeds 50 millimetres per hour."
    if rate > 20:
        return 8, "Rainfall is above 20 millimetres per hour."
    if rate > 2:
        return 4, "Rainfall is above 2 millimetres per hour."
    return 0, "Rainfall is at or below 2 millimetres per hour."


def _assumptions(segment: RoadSegmentInput) -> list[str]:
    supplied = segment.model_fields_set
    return [label for field, label in DEFAULT_LABELS.items() if field not in supplied]


def _recommendations(segment: RoadSegmentInput, score: int) -> list[str]:
    actions: list[str] = []
    if segment.observed_speed_kmh > segment.speed_limit_kmh:
        actions.append("Review operating speeds and consider targeted speed-management measures.")
    if segment.traffic_volume_vph > 3000:
        actions.append(
            "Review congestion, queue management, and separation of conflicting movements."
        )
    if segment.visibility_m < 300:
        actions.append(
            "Inspect sight distance and consider temporary visibility controls "
            "and clearer warnings."
        )
    if segment.rainfall_mm_per_hour > 20 or segment.road_surface in {
        RoadSurface.WET,
        RoadSurface.STANDING_WATER,
        RoadSurface.SNOW_ICE,
    }:
        actions.append(
            "Inspect drainage, surface friction, and weather-related operating controls."
        )
    if segment.lighting in {Lighting.POORLY_LIT, Lighting.UNLIT}:
        actions.append("Review lighting coverage, signs, and night-time conspicuity.")
    if segment.junction_density_per_km >= 3:
        actions.append("Review junction conflict points, crossings, and turning movements.")
    if segment.reported_crashes_last_12_months >= 3:
        actions.append(
            "Investigate recent crash patterns and verify the quality of incident records."
        )
    if segment.vulnerable_road_users_present:
        actions.append(
            "Review pedestrian and cyclist protection, crossing access, and vehicle speeds."
        )
    if score >= 65:
        actions.append("Prioritise an on-site road-safety review by a qualified local team.")
    if not actions:
        actions.append("Continue routine monitoring and maintain existing road-safety controls.")
    return actions


def assess_segment(segment: RoadSegmentInput) -> RiskAssessment:
    """Calculate an explainable 0–100 screening index for one segment."""
    factors: list[RiskFactor] = [
        RiskFactor(
            factor="baseline",
            points=BASELINE_POINTS,
            explanation="Fixed baseline weight applied to every segment.",
        )
    ]

    def add(factor: str, points: int, explanation: str) -> None:
        if points > 0:
            factors.append(RiskFactor(factor=factor, points=points, explanation=explanation))

    overspeed = max(segment.observed_speed_kmh - segment.speed_limit_kmh, 0)
    add(
        "speeding",
        min(round(overspeed * 1.5), 30),
        (
            f"Observed speed is {overspeed:.1f} km/h above the posted limit; "
            "contribution is capped at 30."
        ),
    )

    traffic_points, traffic_reason = _traffic_points(segment.traffic_volume_vph)
    add("traffic_volume", traffic_points, traffic_reason)

    visibility_points, visibility_reason = _visibility_points(segment.visibility_m)
    add("visibility", visibility_points, visibility_reason)

    rainfall_points, rainfall_reason = _rainfall_points(segment.rainfall_mm_per_hour)
    add("rainfall", rainfall_points, rainfall_reason)

    surface_points = {
        RoadSurface.DRY: 0,
        RoadSurface.WET: 5,
        RoadSurface.STANDING_WATER: 14,
        RoadSurface.SNOW_ICE: 18,
        RoadSurface.LOOSE_GRAVEL: 8,
    }[segment.road_surface]
    add(
        "road_surface",
        surface_points,
        f"Surface condition is {segment.road_surface.value.replace('_', ' ')}.",
    )

    lighting_points = {
        Lighting.DAYLIGHT: 0,
        Lighting.STREET_LIT: 2,
        Lighting.POORLY_LIT: 7,
        Lighting.UNLIT: 10,
    }[segment.lighting]
    add(
        "lighting",
        lighting_points,
        f"Lighting condition is {segment.lighting.value.replace('_', ' ')}.",
    )

    road_points = {
        RoadType.MOTORWAY: 2,
        RoadType.ARTERIAL: 4,
        RoadType.COLLECTOR: 3,
        RoadType.LOCAL: 2,
        RoadType.RURAL: 5,
    }[segment.road_type]
    add("road_type", road_points, f"Road context is {segment.road_type.value}.")

    junction_points = min(round(segment.junction_density_per_km * 2), 10)
    add(
        "junction_density",
        junction_points,
        (
            f"Junction density is {segment.junction_density_per_km:.1f} per kilometre; "
            "contribution is capped at 10."
        ),
    )

    crash_points = min(segment.reported_crashes_last_12_months * 2, 15)
    add(
        "crash_history",
        crash_points,
        (
            f"{segment.reported_crashes_last_12_months} reported crashes in the previous "
            "12 months; contribution is capped at 15."
        ),
    )

    time_points = {TimeOfDay.DAY: 0, TimeOfDay.DAWN_DUSK: 4, TimeOfDay.NIGHT: 6}[
        segment.time_of_day
    ]
    add("time_of_day", time_points, f"Time category is {segment.time_of_day.value}.")

    add(
        "vulnerable_road_users",
        5 if segment.vulnerable_road_users_present else 0,
        "Pedestrians or cyclists are reported as present.",
    )

    score = min(sum(factor.points for factor in factors), 100)
    return RiskAssessment(
        segment_id=segment.segment_id,
        risk_score=score,
        risk_band=classify_risk_score(score),
        model_version=MODEL_VERSION,
        score_components=factors,
        assumptions=_assumptions(segment),
        recommendations=_recommendations(segment, score),
        disclaimer=DISCLAIMER,
    )
