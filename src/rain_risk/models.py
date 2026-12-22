"""Validated request and response models for the RAIN service."""

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, field_validator


class RoadSurface(StrEnum):
    DRY = "dry"
    WET = "wet"
    STANDING_WATER = "standing_water"
    SNOW_ICE = "snow_ice"
    LOOSE_GRAVEL = "loose_gravel"


class Lighting(StrEnum):
    DAYLIGHT = "daylight"
    STREET_LIT = "street_lit"
    POORLY_LIT = "poorly_lit"
    UNLIT = "unlit"


class RoadType(StrEnum):
    MOTORWAY = "motorway"
    ARTERIAL = "arterial"
    COLLECTOR = "collector"
    LOCAL = "local"
    RURAL = "rural"


class TimeOfDay(StrEnum):
    DAY = "day"
    DAWN_DUSK = "dawn_dusk"
    NIGHT = "night"


class RiskBand(StrEnum):
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"
    CRITICAL = "critical"


class RoadSegmentInput(BaseModel):
    """Observed conditions for one road segment.

    Fields with defaults are optional observations. The assessment reports which
    defaults were applied so missing data is visible to downstream users.
    """

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
        allow_inf_nan=False,
    )

    segment_id: str | None = Field(default=None, min_length=1, max_length=80)
    speed_limit_kmh: int = Field(ge=1, le=160, strict=True)
    observed_speed_kmh: float = Field(ge=0, le=250)
    traffic_volume_vph: int = Field(default=1000, ge=0, le=20000, strict=True)
    visibility_m: int = Field(default=10000, ge=0, le=20000, strict=True)
    rainfall_mm_per_hour: float = Field(default=0, ge=0, le=300)
    road_surface: RoadSurface = RoadSurface.DRY
    lighting: Lighting = Lighting.DAYLIGHT
    road_type: RoadType = RoadType.LOCAL
    junction_density_per_km: float = Field(default=0, ge=0, le=100)
    reported_crashes_last_12_months: int = Field(default=0, ge=0, le=1000, strict=True)
    time_of_day: TimeOfDay = TimeOfDay.DAY
    vulnerable_road_users_present: bool = Field(default=False, strict=True)

    @field_validator("segment_id")
    @classmethod
    def reject_control_characters(cls, value: str | None) -> str | None:
        has_control_character = value is not None and any(
            ord(character) < 32 or ord(character) == 127 for character in value
        )
        if has_control_character:
            raise ValueError("segment_id must not contain control characters")
        return value


class RiskFactor(BaseModel):
    """One positive contribution to the screening score."""

    factor: str
    points: int = Field(ge=0, le=100)
    explanation: str


class RiskAssessment(BaseModel):
    """Explainable assessment result; the score is not a crash probability."""

    segment_id: str | None
    risk_score: int = Field(ge=0, le=100)
    risk_band: RiskBand
    model_version: str
    score_components: list[RiskFactor]
    assumptions: list[str]
    recommendations: list[str]
    disclaimer: str


class BatchAssessmentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    assessments: list[RoadSegmentInput] = Field(min_length=1, max_length=100)


class BatchAssessmentResponse(BaseModel):
    count: int = Field(ge=1, le=100)
    results: list[RiskAssessment]
