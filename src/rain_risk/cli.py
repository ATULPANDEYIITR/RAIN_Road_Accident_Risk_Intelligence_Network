"""Command-line demonstration for the RAIN scoring engine."""

import json

from rain_risk.engine import assess_segment
from rain_risk.models import RoadSegmentInput


def main() -> None:
    sample = RoadSegmentInput(
        segment_id="demo-road-001",
        speed_limit_kmh=50,
        observed_speed_kmh=64,
        traffic_volume_vph=2400,
        visibility_m=800,
        rainfall_mm_per_hour=4,
        road_surface="wet",
        lighting="street_lit",
        road_type="arterial",
        junction_density_per_km=2.5,
        reported_crashes_last_12_months=2,
        time_of_day="dawn_dusk",
        vulnerable_road_users_present=True,
    )
    print(json.dumps(assess_segment(sample).model_dump(mode="json"), indent=2))


if __name__ == "__main__":
    main()
