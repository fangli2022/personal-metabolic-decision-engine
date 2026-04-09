"""Parameter fitting service for Personal Metabolic Decision Engine v1."""

from __future__ import annotations

from app.backtesting.calibration import build_calibration_report
from app.backtesting.harness import replay_backtest
from app.core.models import FitParamsRequest, FitParamsResponse
from app.engine.confidence import combine_confidence, data_quality_score, event_confidence_score, fit_quality_score
from app.engine.diagnostics import build_fit_diagnostics
from app.fitting.optimizer import fit_user_params
from app.preprocessing.pipeline import preprocess_cgm_readings


def run_fit_params(request: FitParamsRequest) -> FitParamsResponse:
    """
    Run preprocessing first, then optimizer-based parameter fitting,
    and attach richer diagnostics + confidence breakdown + replay backtesting report.
    """
    preprocess_result = preprocess_cgm_readings(request.cgm_readings)

    normalized_request = FitParamsRequest(
        user_id=request.user_id,
        cgm_readings=preprocess_result.readings,
        meal_events=request.meal_events,
        exercise_events=request.exercise_events,
    )
    response = fit_user_params(normalized_request)

    confidence = combine_confidence(
        event_conf=event_confidence_score(request.meal_events, request.exercise_events),
        data_quality=data_quality_score(
            original_count=preprocess_result.original_count,
            cleaned_count=preprocess_result.cleaned_count,
            interpolated_count=preprocess_result.interpolated_count,
            flagged_outlier_count=len(preprocess_result.flagged_outlier_indices),
        ),
        fit_quality=fit_quality_score(
            rmse=response.fit_report.rmse,
            peak_error_median=response.fit_report.peak_error_median,
            peak_time_error_median_min=response.fit_report.peak_time_error_median_min,
            segments_used=response.fit_report.segments_used,
        ),
        horizon_min=120,
    )

    diagnostics = build_fit_diagnostics(
        preprocess_result=preprocess_result,
        fit_report=response.fit_report,
        confidence=confidence,
    )

    replay_results = replay_backtest(normalized_request, response.params)
    diagnostics["backtesting"] = {
        "segments": [
            {
                "segment_id": r.segment_id,
                "segment_type": r.segment_type,
                "observed_peak_glucose": round(r.observed_peak_glucose, 4),
                "predicted_peak_glucose": round(r.predicted_peak_glucose, 4),
                "peak_error": round(r.peak_error, 4),
                "observed_peak_time_min": r.observed_peak_time_min,
                "predicted_peak_time_min": r.predicted_peak_time_min,
                "peak_time_error_min": r.peak_time_error_min,
                "observed_auc_above_baseline": round(r.observed_auc_above_baseline, 4),
                "predicted_auc_above_baseline": round(r.predicted_auc_above_baseline, 4),
                "auc_error": round(r.auc_error, 4),
                "observed_nadir_glucose": round(r.observed_nadir_glucose, 4),
                "predicted_nadir_glucose": round(r.predicted_nadir_glucose, 4),
                "nadir_error": round(r.nadir_error, 4),
                "rmse": round(r.rmse, 4),
                "n_points": r.n_points,
            }
            for r in replay_results
        ],
        "calibration_report": build_calibration_report(replay_results),
    }

    response.diagnostics = diagnostics
    return response
