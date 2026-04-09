"""Bounded parameter optimizer using scipy.optimize.minimize.

Strategy:
  - Start from default priors.
  - Minimise total_loss across all fit segments.
  - Apply hard bounds to all parameters.
  - Post-process to enforce abs_a > abs_b and w1 + w2 == 1.
"""

from __future__ import annotations

import math

import numpy as np
from scipy.optimize import minimize

from app.core.models import FitParamsRequest, FitParamsResponse, FitReport, UserParams
from app.engine.metrics import nadir_glucose, peak_glucose, peak_time_min
from app.engine.simulator import simulate_forecast
from app.fitting.objective import total_loss
from app.fitting.priors import bounds_list, default_x0, params_from_vector
from app.fitting.segment_builder import FitSegment, build_fit_segments


def _objective(x: np.ndarray, segments: list[FitSegment]) -> float:
    params_dict = params_from_vector(x.tolist())
    return total_loss(segments, params_dict)


def _compute_fit_report(
    segments: list[FitSegment],
    params: UserParams,
) -> FitReport:
    """Compute fit quality metrics across all segments."""
    peak_errors: list[float] = []
    peak_time_errors: list[int] = []
    sq_errors_all: list[float] = []

    for seg in segments:
        ref_time = seg.cgm_readings[0].ts
        current_glucose = seg.cgm_readings[0].glucose
        horizon_min = max(
            int((r.ts - ref_time).total_seconds() / 60.0)
            for r in seg.cgm_readings
        )

        predicted = simulate_forecast(
            current_glucose=current_glucose,
            current_time=ref_time,
            meals=seg.meal_events,
            exercises=seg.exercise_events,
            params=params,
            horizon_min=max(horizon_min, 5),
            dt_min=5,
        )

        pred_map = {p.t_min: p.glucose for p in predicted}
        seg_ref_time = seg.cgm_readings[0].ts
        for obs in seg.cgm_readings:
            t_min = int(round((obs.ts - seg_ref_time).total_seconds() / 60.0))
            nearest_t = min(pred_map.keys(), key=lambda t: abs(t - t_min))
            sq_errors_all.append((pred_map[nearest_t] - obs.glucose) ** 2)

        # Use observed glucose values directly
        obs_glucose_values = [r.glucose for r in seg.cgm_readings]
        obs_peak = max(obs_glucose_values)
        pred_peak = peak_glucose(predicted)
        peak_errors.append(abs(pred_peak - obs_peak))

        # Compute observed peak time relative to segment start
        seg_ref_time = seg.cgm_readings[0].ts
        obs_peak_idx = obs_glucose_values.index(obs_peak)
        obs_pt = int(round((seg.cgm_readings[obs_peak_idx].ts - seg_ref_time).total_seconds() / 60.0))
        pred_pt = peak_time_min(predicted)
        peak_time_errors.append(abs(pred_pt - obs_pt))

    rmse = math.sqrt(sum(sq_errors_all) / len(sq_errors_all)) if sq_errors_all else 0.0
    peak_err_median = float(np.median(peak_errors)) if peak_errors else 0.0
    peak_time_median = int(np.median(peak_time_errors)) if peak_time_errors else 0

    constraints_satisfied = (
        params.abs_a > params.abs_b
        and abs(params.w1 + params.w2 - 1.0) < 1e-6
        and 70.0 <= params.g_base <= 110.0
    )

    return FitReport(
        rmse=round(rmse, 4),
        peak_error_median=round(peak_err_median, 4),
        peak_time_error_median_min=peak_time_median,
        segments_used=len(segments),
        constraints_satisfied=constraints_satisfied,
    )


def fit_user_params(request: FitParamsRequest) -> FitParamsResponse:
    """Fit user parameters from historical CGM + event data.

    Args:
        request: Fit parameters request including CGM readings and events.

    Returns:
        FitParamsResponse with fitted UserParams and FitReport.
    """
    segments = build_fit_segments(request)

    x0 = np.array(default_x0())
    bounds = bounds_list()

    if segments:
        result = minimize(
            _objective,
            x0,
            args=(segments,),
            method="L-BFGS-B",
            bounds=bounds,
            options={"maxiter": 200, "ftol": 1e-8},
        )
        x_opt = result.x.tolist()
    else:
        x_opt = x0.tolist()

    params_dict = params_from_vector(x_opt)

    params = UserParams(
        g_base=params_dict["g_base"],
        k_ins=params_dict["k_ins"],
        k_ex=params_dict["k_ex"],
        hepatic_base=params_dict["hepatic_base"],
        abs_a=params_dict["abs_a"],
        abs_b=params_dict["abs_b"],
        w1=params_dict["w1"],
        w2=round(1.0 - params_dict["w1"], 10),
    )

    fit_report = _compute_fit_report(segments, params)

    return FitParamsResponse(
        params=params,
        fit_report=fit_report,
    )
