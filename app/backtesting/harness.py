"""Replay-based backtesting harness for Personal Metabolic Decision Engine v1."""

from __future__ import annotations

from dataclasses import dataclass

from app.core.models import FitParamsRequest, ForecastPoint, UserParams
from app.engine.metrics import auc_above_baseline, nadir_glucose, peak_glucose, peak_time_min
from app.engine.simulator import simulate_forecast
from app.fitting.segment_builder import build_fit_segments


@dataclass
class ReplayResult:
    """Single replay evaluation result."""
    segment_id: str
    segment_type: str
    observed_peak_glucose: float
    predicted_peak_glucose: float
    peak_error: float
    observed_peak_time_min: int
    predicted_peak_time_min: int
    peak_time_error_min: int
    observed_auc_above_baseline: float
    predicted_auc_above_baseline: float
    auc_error: float
    observed_nadir_glucose: float
    predicted_nadir_glucose: float
    nadir_error: float
    rmse: float
    n_points: int


def _observed_points_from_segment(segment) -> tuple[object, float, list[ForecastPoint]]:
    """Convert observed CGM readings in a segment into relative ForecastPoint list."""
    ref_time = segment.cgm_readings[0].ts
    current_glucose = segment.cgm_readings[0].glucose
    observed = [
        ForecastPoint(
            t_min=int(round((reading.ts - ref_time).total_seconds() / 60.0)),
            glucose=reading.glucose,
        )
        for reading in segment.cgm_readings
    ]
    return ref_time, current_glucose, observed


def _interpolate_predicted(predicted: list[ForecastPoint], t_min: int) -> float:
    """Get predicted glucose at exact observed grid point; fallback to nearest."""
    exact = next((point.glucose for point in predicted if point.t_min == t_min), None)
    if exact is not None:
        return exact
    nearest = min(predicted, key=lambda point: abs(point.t_min - t_min))
    return nearest.glucose


def replay_segment(segment, params: UserParams) -> ReplayResult:
    """Replay a single historical segment using fitted params."""
    ref_time, current_glucose, observed = _observed_points_from_segment(segment)
    horizon_min = max(point.t_min for point in observed)

    predicted = simulate_forecast(
        current_glucose=current_glucose,
        current_time=ref_time,
        meals=segment.meal_events,
        exercises=segment.exercise_events,
        params=params,
        horizon_min=horizon_min,
        dt_min=5,
    )

    sq_errors = []
    for obs in observed:
        pred = _interpolate_predicted(predicted, obs.t_min)
        sq_errors.append((pred - obs.glucose) ** 2)
    rmse = (sum(sq_errors) / len(sq_errors)) ** 0.5 if sq_errors else 0.0

    observed_peak = peak_glucose(observed)
    predicted_peak = peak_glucose(predicted)
    observed_peak_t = peak_time_min(observed)
    predicted_peak_t = peak_time_min(predicted)

    observed_auc = auc_above_baseline(observed, baseline=params.g_base)
    predicted_auc = auc_above_baseline(predicted, baseline=params.g_base)

    observed_nadir = nadir_glucose(observed)
    predicted_nadir = nadir_glucose(predicted)

    return ReplayResult(
        segment_id=segment.segment_id,
        segment_type=segment.segment_type,
        observed_peak_glucose=observed_peak,
        predicted_peak_glucose=predicted_peak,
        peak_error=abs(predicted_peak - observed_peak),
        observed_peak_time_min=observed_peak_t,
        predicted_peak_time_min=predicted_peak_t,
        peak_time_error_min=abs(predicted_peak_t - observed_peak_t),
        observed_auc_above_baseline=observed_auc,
        predicted_auc_above_baseline=predicted_auc,
        auc_error=abs(predicted_auc - observed_auc),
        observed_nadir_glucose=observed_nadir,
        predicted_nadir_glucose=predicted_nadir,
        nadir_error=abs(predicted_nadir - observed_nadir),
        rmse=rmse,
        n_points=len(observed),
    )


def replay_backtest(request: FitParamsRequest, params: UserParams) -> list[ReplayResult]:
    """Run replay-based backtesting over all fit segments."""
    segments = build_fit_segments(request)
    return [replay_segment(segment, params) for segment in segments]
