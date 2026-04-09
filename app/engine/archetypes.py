"""Archetype labeling — map user params + forecast behaviour to descriptive labels.

Labels are deterministic given the same inputs.
"""

from __future__ import annotations

from app.core.models import ForecastPoint, UserParams
from app.engine.metrics import dip_risk, peak_glucose, prolonged_elevation_risk


def label_insulin_sensitivity(params: UserParams) -> str:
    """Label based on k_ins (clearance sensitivity)."""
    if params.k_ins >= 0.03:
        return "high_insulin_sensitivity"
    if params.k_ins >= 0.015:
        return "normal_insulin_sensitivity"
    return "low_insulin_sensitivity"


def label_absorption_speed(params: UserParams) -> str:
    """Label based on fast-phase absorption rate abs_a."""
    if params.abs_a >= 0.07:
        return "fast_absorber"
    if params.abs_a >= 0.04:
        return "normal_absorber"
    return "slow_absorber"


def label_exercise_responder(params: UserParams) -> str:
    """Label based on exercise sensitivity k_ex."""
    if params.k_ex >= 1.0:
        return "high_exercise_responder"
    if params.k_ex >= 0.4:
        return "moderate_exercise_responder"
    return "low_exercise_responder"


def label_forecast_behaviour(forecast: list[ForecastPoint], baseline: float) -> list[str]:
    """Add behavioural labels based on forecast trajectory."""
    labels: list[str] = []

    peak = peak_glucose(forecast)
    if peak > 180:
        labels.append("post_meal_spike_risk")
    elif peak > 140:
        labels.append("moderate_post_meal_rise")
    else:
        labels.append("controlled_glucose_response")

    dr = dip_risk(forecast, baseline)
    if dr in ("medium", "high"):
        labels.append(f"dip_risk_{dr}")

    per = prolonged_elevation_risk(forecast, baseline)
    if per in ("medium", "high"):
        labels.append(f"prolonged_elevation_{per}")

    return labels


def build_archetypes(
    params: UserParams,
    forecast: list[ForecastPoint],
) -> list[str]:
    """Return all applicable archetype labels for this user/forecast."""
    labels: list[str] = [
        label_insulin_sensitivity(params),
        label_absorption_speed(params),
        label_exercise_responder(params),
    ]
    labels.extend(label_forecast_behaviour(forecast, params.g_base))
    return labels
