from pathlib import Path

from app.dashboard.report_builder import build_html_report


def test_build_html_report(tmp_path: Path) -> None:
    template = tmp_path / "template.html"
    output = tmp_path / "report.html"

    template.write_text(
        "<html><body>{{peak_glucose}} {{model_confidence}} {{recommendation_json}}</body></html>",
        encoding="utf-8",
    )

    report = build_html_report(
        template_path=template,
        output_path=output,
        forecast_response={
            "summary": {"peak_glucose": 140.0, "peak_time_min": 30, "dip_risk": "low"},
            "model_confidence": 0.82,
            "recommendation": {"best_action": "Walk 15 minutes"},
            "diagnostics": {},
        },
        fit_response={"diagnostics": {"backtesting": {"calibration_report": {}, "segments": []}}},
    )
    assert report.exists()
    assert "140.0" in report.read_text(encoding="utf-8")
