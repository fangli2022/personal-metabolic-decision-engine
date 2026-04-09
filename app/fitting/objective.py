"""Fitting objective / loss function.

Loss = w_mse * MSE
     + w_peak * mean_peak_error
     + w_nadir * mean_nadir_error
     + w_reg * L2_regularisation

Lower loss = better fit.
"""

from __future__ import annotations

from app.engine.metrics import nadir_glucose, peak_glucose
from app.engine.simulator import simulate_forecast
from app.fitting.segment_builder import FitSegment

# Loss weights
_W_MSE = 0.5
_W_PEAK = 0.3
_W_NADIR = 0.1
_W_REG = 0.1

# Regularisation targets (prior means)
_REG_TARGETS = {
    "k_ins": 0.018,
    "k_ex": 0.50,
    "abs_a": 0.055,
    "abs_b": 0.012,
}
_REG_SCALE = 100.0  # penalty scale for deviations from prior


def _mse_for_segment(predicted_map: dict[int, float], observed, ref_time) -> float:
    """Mean squared error between predicted and observed glucose values."""
    errors: list[float] = []
    for obs in observed:
        t_min = int(round((obs.ts - ref_time).total_seconds() / 60.0))
        pred = predicted_map.get(t_min)
        if pred is None:
            # Nearest-neighbour fallback
            nearest_t = min(predicted_map.keys(), key=lambda t: abs(t - t_min))
            pred = predicted_map[nearest_t]
        errors.append((pred - obs.glucose) ** 2)
    return sum(errors) / len(errors) if errors else 0.0


def _predicted_map(predicted) -> dict[int, float]:
    return {p.t_min: p.glucose for p in predicted}


def segment_loss(segment: FitSegment, params_dict: dict) -> float:
    """Compute loss for a single segment given parameter dict."""
    from app.core.models import UserParams

    try:
        params = UserParams(
            g_base=params_dict["g_base"],
            k_ins=params_dict["k_ins"],
            k_ex=params_dict["k_ex"],
            hepatic_base=params_dict["hepatic_base"],
            abs_a=params_dict["abs_a"],
            abs_b=params_dict["abs_b"],
            w1=params_dict["w1"],
            w2=params_dict["w2"],
        )
    except Exception:
        return 1e6  # Invalid params — large penalty

    ref_time = segment.cgm_readings[0].ts
    current_glucose = segment.cgm_readings[0].glucose
    horizon_min = max(
        int((r.ts - ref_time).total_seconds() / 60.0)
        for r in segment.cgm_readings
    )

    predicted = simulate_forecast(
        current_glucose=current_glucose,
        current_time=ref_time,
        meals=segment.meal_events,
        exercises=segment.exercise_events,
        params=params,
        horizon_min=max(horizon_min, 5),
        dt_min=5,
    )

    ref_time = segment.cgm_readings[0].ts
    pmap = _predicted_map(predicted)
    mse = _mse_for_segment(pmap, segment.cgm_readings, ref_time)

    obs_peak = peak_glucose(segment.cgm_readings)
    pred_peak = peak_glucose(predicted)
    peak_err = abs(pred_peak - obs_peak)

    obs_nadir = nadir_glucose(segment.cgm_readings)
    pred_nadir = nadir_glucose(predicted)
    nadir_err = abs(pred_nadir - obs_nadir)

    # L2 regularisation toward prior means
    reg = sum(
        ((params_dict.get(k, v) - v) / v) ** 2
        for k, v in _REG_TARGETS.items()
    ) / len(_REG_TARGETS)

    return _W_MSE * mse + _W_PEAK * peak_err + _W_NADIR * nadir_err + _W_REG * _REG_SCALE * reg


def total_loss(segments: list[FitSegment], params_dict: dict) -> float:
    """Mean loss across all segments."""
    if not segments:
        return 0.0
    losses = [segment_loss(seg, params_dict) for seg in segments]
    return sum(losses) / len(losses)
