"""HTML report builder for PMDE evaluation outputs."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def build_html_report(
    *,
    template_path: str | Path,
    output_path: str | Path,
    forecast_response: dict[str, Any] | None = None,
    fit_response: dict[str, Any] | None = None,
) -> Path:
    template = Path(template_path).read_text(encoding="utf-8")

    forecast_response = forecast_response or {}
    fit_response = fit_response or {}

    summary = forecast_response.get("summary", {})
    recommendation = forecast_response.get("recommendation", {})
    diagnostics = forecast_response.get("diagnostics", {})
    fit_diagnostics = fit_response.get("diagnostics", {})
    backtesting = fit_diagnostics.get("backtesting", {})
    calibration = backtesting.get("calibration_report", {})
    segments = backtesting.get("segments", [])

    replacements = {
        "{{peak_glucose}}": str(summary.get("peak_glucose", "")),
        "{{peak_time_min}}": str(summary.get("peak_time_min", "")),
        "{{model_confidence}}": str(forecast_response.get("model_confidence", "")),
        "{{dip_risk}}": str(summary.get("dip_risk", "")),
        "{{recommendation_json}}": json.dumps(recommendation, indent=2),
        "{{diagnostics_json}}": json.dumps(diagnostics, indent=2),
        "{{calibration_json}}": json.dumps(calibration, indent=2),
        "{{segments_json}}": json.dumps(segments, indent=2),
    }

    html = template
    for key, value in replacements.items():
        html = html.replace(key, value)

    output_path = Path(output_path)
    output_path.write_text(html, encoding="utf-8")
    return output_path
