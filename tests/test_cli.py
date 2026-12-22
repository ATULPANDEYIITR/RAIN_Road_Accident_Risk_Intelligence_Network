import json

from rain_risk.cli import main


def test_cli_prints_a_structured_assessment(capsys) -> None:
    main()
    output = json.loads(capsys.readouterr().out)

    assert output["segment_id"] == "demo-road-001"
    assert 0 <= output["risk_score"] <= 100
    assert output["risk_band"] in {"low", "moderate", "high", "critical"}
