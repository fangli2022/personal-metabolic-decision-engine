"""Diagnostic metadata builders for fit and forecast responses."""

from __future__ import annotations

from typing import Any

from app.core.models import FitReport


def build_fit_diagnostics(
    preprocess_result: Any,
    fit_report: FitReport,
    confidence: float,
) -> dict[str, Any]:
    """Build diagnostic dictionary for a fit response.

    Args:
        preprocess_result: Output of preprocess_cgm_readings.
        fit_report: Fit quality report.
        confidence: Composite model confidence score.

    Returns:
        Diagnostics dict to attach to the FitParamsResponse.
    """
    return {
        "confidence": confidence,
        "preprocessing": {
            "original_count": preprocess_result.original_count,
            "cleaned_count": preprocess_result.cleaned_count,
            "interpolated_count": preprocess_result.interpolated_count,
            "flagged_outlier_count": len(preprocess_result.flagged_outlier_indices),
            "flagged_outlier_indices": preprocess_result.flagged_outlier_indices,
        },
        "fit_report": {
            "rmse": fit_report.rmse,
            "peak_error_median": fit_report.peak_error_median,
            "peak_time_error_median_min": fit_report.peak_time_error_median_min,
            "segments_used": fit_report.segments_used,
            "constraints_satisfied": fit_report.constraints_satisfied,
        },
    }


def build_forecast_diagnostics(
    model_confidence: float,
    n_meals: int,
    n_exercises: int,
    horizon_min: int,
    dt_min: int,
) -> dict[str, Any]:
    """Build diagnostic dictionary for a forecast response."""
    return {
        "model_confidence": model_confidence,
        "inputs": {
            "n_meals": n_meals,
            "n_exercises": n_exercises,
            "horizon_min": horizon_min,
            "dt_min": dt_min,
        },
    }
