"""Calibration report generation for replay-based backtesting."""

from __future__ import annotations

from app.backtesting.harness import ReplayResult


def _safe_mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def build_calibration_report(results: list[ReplayResult]) -> dict:
    """Aggregate replay results into calibration and backtesting diagnostics."""
    if not results:
        return {
            "n_segments": 0,
            "overall": {},
            "by_segment_type": {},
            "calibration_bins": [],
        }

    overall = {
        "mean_rmse": round(_safe_mean([r.rmse for r in results]), 4),
        "mean_peak_error": round(_safe_mean([r.peak_error for r in results]), 4),
        "mean_peak_time_error_min": round(_safe_mean([r.peak_time_error_min for r in results]), 4),
        "mean_auc_error": round(_safe_mean([r.auc_error for r in results]), 4),
        "mean_nadir_error": round(_safe_mean([r.nadir_error for r in results]), 4),
    }

    by_type = {}
    segment_types = sorted(set(r.segment_type for r in results))
    for segment_type in segment_types:
        bucket = [r for r in results if r.segment_type == segment_type]
        by_type[segment_type] = {
            "count": len(bucket),
            "mean_rmse": round(_safe_mean([r.rmse for r in bucket]), 4),
            "mean_peak_error": round(_safe_mean([r.peak_error for r in bucket]), 4),
            "mean_peak_time_error_min": round(_safe_mean([r.peak_time_error_min for r in bucket]), 4),
            "mean_auc_error": round(_safe_mean([r.auc_error for r in bucket]), 4),
            "mean_nadir_error": round(_safe_mean([r.nadir_error for r in bucket]), 4),
        }

    bin_edges = [(0, 120), (120, 140), (140, 160), (160, 500)]
    calibration_bins = []
    for low, high in bin_edges:
        bucket = [r for r in results if low <= r.predicted_peak_glucose < high]
        if not bucket:
            continue
        calibration_bins.append(
            {
                "predicted_peak_bin": f"[{low},{high})",
                "count": len(bucket),
                "mean_predicted_peak": round(_safe_mean([r.predicted_peak_glucose for r in bucket]), 4),
                "mean_observed_peak": round(_safe_mean([r.observed_peak_glucose for r in bucket]), 4),
                "mean_peak_gap": round(
                    _safe_mean([r.predicted_peak_glucose - r.observed_peak_glucose for r in bucket]), 4
                ),
            }
        )

    return {
        "n_segments": len(results),
        "overall": overall,
        "by_segment_type": by_type,
        "calibration_bins": calibration_bins,
    }
