"""Discrete-time glucose simulation loop.

Core state equation:
    G_next = G_current + dt * (meal_rate - clear_rate - exercise_rate + hepatic_rate)

All rates in mg/dL per minute; dt in minutes; G in mg/dL.
Output is clipped to [MIN_GLUCOSE_MGDL, MAX_GLUCOSE_MGDL].
"""

from __future__ import annotations

from datetime import datetime

from app.core.constants import MAX_GLUCOSE_MGDL, MIN_GLUCOSE_MGDL
from app.core.models import ExerciseEvent, ForecastPoint, MealEvent, UserParams
from app.engine.clearance import clearance_rate
from app.engine.exercise import exercise_rate
from app.engine.hepatic import hepatic_rate
from app.engine.meal import meal_absorption_rate


def _meal_rate_at(
    t_min: int,
    meals: list[MealEvent],
    current_time: datetime,
    params: UserParams,
    dt_min: int,
) -> float:
    """Sum of all meal absorption rates at the midpoint of step t_min."""
    tau_midpoint_offset = dt_min / 2.0
    total = 0.0
    for meal in meals:
        meal_offset_min = (meal.ts - current_time).total_seconds() / 60.0
        tau = (t_min - dt_min + tau_midpoint_offset) - meal_offset_min
        total += meal_absorption_rate(
            tau=tau,
            carbs_g=meal.carbs_g,
            abs_a=params.abs_a,
            abs_b=params.abs_b,
            w1=params.w1,
            w2=params.w2,
            gi_proxy=meal.gi_proxy,
            fat_g=meal.fat_g,
            fiber_g=meal.fiber_g,
            protein_g=meal.protein_g,
            k_fat_delay=params.k_fat_delay,
            k_fiber_blunt=params.k_fiber_blunt,
            k_protein_smooth=params.k_protein_smooth,
        )
    return total


def _exercise_rate_at(
    t_min: int,
    exercises: list[ExerciseEvent],
    current_time: datetime,
    params: UserParams,
    dt_min: int,
) -> float:
    """Sum of exercise rates at the midpoint of step t_min."""
    tau_midpoint = t_min - dt_min / 2.0
    total = 0.0
    for ex in exercises:
        ex_start_min = (ex.start_ts - current_time).total_seconds() / 60.0
        t_relative = tau_midpoint - ex_start_min
        total += exercise_rate(
            t_relative=t_relative,
            duration_min=ex.duration_min,
            intensity=ex.intensity * ex.confidence,
            k_ex=params.k_ex,
        )
    return total


def simulate_forecast(
    current_glucose: float,
    current_time: datetime,
    meals: list[MealEvent],
    exercises: list[ExerciseEvent],
    params: UserParams,
    horizon_min: int = 120,
    dt_min: int = 5,
) -> list[ForecastPoint]:
    """Run the discrete-time glucose simulation.

    Args:
        current_glucose: Starting glucose in mg/dL.
        current_time: Wall-clock time at t=0 (used to compute event offsets).
        meals: List of meal events with timestamps.
        exercises: List of exercise events with start timestamps.
        params: User-fitted model parameters.
        horizon_min: Forecast duration in minutes.
        dt_min: Time step in minutes.

    Returns:
        List of ForecastPoint covering t=0 to t=horizon_min.
    """
    n_steps = horizon_min // dt_min
    glucose = current_glucose
    points: list[ForecastPoint] = [ForecastPoint(t_min=0, glucose=glucose)]

    for step in range(1, n_steps + 1):
        t_min = step * dt_min

        m_rate = _meal_rate_at(t_min, meals, current_time, params, dt_min)
        ex_rate = _exercise_rate_at(t_min, exercises, current_time, params, dt_min)
        c_rate = clearance_rate(glucose, params.g_base, params.k_ins)
        h_rate = hepatic_rate(params.hepatic_base)

        delta = dt_min * (m_rate - c_rate - ex_rate + h_rate)
        glucose = glucose + delta
        glucose = max(MIN_GLUCOSE_MGDL, min(MAX_GLUCOSE_MGDL, glucose))

        points.append(ForecastPoint(t_min=t_min, glucose=glucose))

    return points


def compute_forecast_bands(
    forecast: list[ForecastPoint],
    model_confidence: float,
) -> list[dict]:
    """Compute simple symmetric prediction bands scaled by uncertainty.

    Band width = (1 - confidence) * 30 mg/dL (heuristic for v1).

    Returns a list of dicts with t_min, lower_glucose, upper_glucose.
    """
    half_width = (1.0 - model_confidence) * 30.0
    bands = []
    for point in forecast:
        bands.append(
            {
                "t_min": point.t_min,
                "lower_glucose": round(max(MIN_GLUCOSE_MGDL, point.glucose - half_width), 2),
                "upper_glucose": round(min(MAX_GLUCOSE_MGDL, point.glucose + half_width), 2),
            }
        )
    return bands
