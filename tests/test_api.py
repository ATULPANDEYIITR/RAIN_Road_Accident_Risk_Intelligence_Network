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
    assert response.json()["app"] == "/app"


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


def test_readiness_probe_reports_loaded_scoring_engine() -> None:
    response = client.get("/health/ready")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ready",
        "checks": {"scoring_engine": "available"},
    }


def test_request_id_and_security_headers_are_added() -> None:
    response = client.get("/health", headers={"X-Request-ID": "client-trace-17"})

    assert response.headers["X-Request-ID"] == "client-trace-17"
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["Referrer-Policy"] == "no-referrer"
    assert response.headers["Cache-Control"] == "no-store"


def test_invalid_request_id_is_replaced() -> None:
    response = client.get("/health", headers={"X-Request-ID": "bad\\nrequest-id"})

    request_id = response.headers["X-Request-ID"]
    assert request_id != "bad\\nrequest-id"
    assert len(request_id) == 32
    assert all(character in "0123456789abcdef" for character in request_id)


def test_dashboard_route_serves_accessible_html() -> None:
    response = client.get("/app")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert "RAIN | Road Intelligence" in response.text
    assert 'aria-label="Main navigation"' in response.text
    assert "/static/styles.css" in response.text


def test_dashboard_assets_are_served_by_fastapi() -> None:
    stylesheet = client.get("/static/styles.css")
    script = client.get("/static/app.js")
    icon = client.get("/static/mark.svg")

    assert stylesheet.status_code == 200
    assert "prefers-reduced-motion" in stylesheet.text
    assert script.status_code == 200
    assert "risk-assessments/summary" in script.text
    assert icon.status_code == 200
    assert "<svg" in icon.text
