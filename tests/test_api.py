from fastapi.testclient import TestClient

from rain_risk.api import app

client = TestClient(app)


BASE_SEGMENT = {"speed_limit_kmh": 50, "observed_speed_kmh": 48}


def test_health_endpoint() -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_root_endpoint_discloses_docs_and_health() -> None:
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["docs"] == "/docs"
    assert response.json()["health"] == "/health"


def test_model_info_discloses_uncalibrated_score_semantics() -> None:
    response = client.get("/api/v1/model-info")

    assert response.status_code == 200
    assert response.json()["calibration_status"] == "not_calibrated"
    assert "not a crash probability" in response.json()["score_semantics"]


def test_single_assessment_endpoint() -> None:
    response = client.post("/api/v1/risk-assessments", json=BASE_SEGMENT)

    assert response.status_code == 200
    assert response.json()["risk_score"] == 14
    assert response.json()["risk_band"] == "low"


def test_batch_endpoint_returns_each_assessment() -> None:
    response = client.post(
        "/api/v1/risk-assessments/batch",
        json={"assessments": [BASE_SEGMENT, {**BASE_SEGMENT, "segment_id": "B-2"}]},
    )

    assert response.status_code == 200
    assert response.json()["count"] == 2
    assert len(response.json()["results"]) == 2
    assert response.json()["results"][1]["segment_id"] == "B-2"


def test_portfolio_summary_endpoint_reports_aggregate_metrics() -> None:
    response = client.post(
        "/api/v1/risk-assessments/summary",
        json={
            "assessments": [
                BASE_SEGMENT,
                {
                    **BASE_SEGMENT,
                    "segment_id": "B-2",
                    "observed_speed_kmh": 80,
                    "traffic_volume_vph": 5000,
                },
            ]
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["assessment_count"] == 2
    assert body["risk_band_counts"]["low"] == 1
    assert body["high_or_critical_count"] == 1
    assert body["observation_completeness_percentage"] == 5.0
    assert body["factor_contributions"][0]["factor"] == "speeding"
