import pytest
from fastapi.testclient import TestClient

from rain_risk.api import app
from rain_risk.models import RoadSegmentInput

client = TestClient(app)


def test_speed_limit_must_be_positive() -> None:
    response = client.post(
        "/api/v1/risk-assessments",
        json={"speed_limit_kmh": 0, "observed_speed_kmh": 20},
    )

    assert response.status_code == 422


def test_unknown_fields_are_rejected() -> None:
    response = client.post(
        "/api/v1/risk-assessments",
        json={"speed_limit_kmh": 50, "observed_speed_kmh": 45, "unreviewed_field": True},
    )

    assert response.status_code == 422


def test_unknown_enum_values_are_rejected() -> None:
    response = client.post(
        "/api/v1/risk-assessments",
        json={"speed_limit_kmh": 50, "observed_speed_kmh": 45, "road_surface": "lava"},
    )

    assert response.status_code == 422


def test_batch_must_contain_one_to_one_hundred_assessments() -> None:
    empty = client.post("/api/v1/risk-assessments/batch", json={"assessments": []})
    too_many = client.post(
        "/api/v1/risk-assessments/batch",
        json={
            "assessments": [{"speed_limit_kmh": 50, "observed_speed_kmh": 45} for _ in range(101)]
        },
    )

    assert empty.status_code == 422
    assert too_many.status_code == 422


def test_segment_identifier_is_trimmed_and_cannot_be_blank() -> None:
    segment = RoadSegmentInput(segment_id="  A-19  ", speed_limit_kmh=50, observed_speed_kmh=45)
    assert segment.segment_id == "A-19"

    response = client.post(
        "/api/v1/risk-assessments",
        json={"segment_id": "   ", "speed_limit_kmh": 50, "observed_speed_kmh": 45},
    )
    assert response.status_code == 422


def test_segment_identifier_rejects_control_characters() -> None:
    response = client.post(
        "/api/v1/risk-assessments",
        json={"segment_id": "unsafe\nlabel", "speed_limit_kmh": 50, "observed_speed_kmh": 45},
    )
    assert response.status_code == 422


def test_non_finite_measurements_are_rejected() -> None:
    response = client.post(
        "/api/v1/risk-assessments",
        content='{"speed_limit_kmh":50,"observed_speed_kmh":NaN}',
        headers={"content-type": "application/json"},
    )

    assert response.status_code == 422


def test_server_rejects_invalid_port(monkeypatch) -> None:
    from rain_risk import server

    monkeypatch.setenv("RAIN_PORT", "70000")
    with pytest.raises(SystemExit, match="RAIN_PORT must be an integer"):
        server.main()


def test_validation_error_does_not_echo_unknown_field_value() -> None:
    response = client.post(
        "/api/v1/risk-assessments",
        json={
            "speed_limit_kmh": 50,
            "observed_speed_kmh": 45,
            "unreviewed_field": "PRIVATE-VEHICLE-IDENTIFIER-987",
        },
    )

    assert response.status_code == 422
    assert "PRIVATE-VEHICLE-IDENTIFIER-987" not in response.text
