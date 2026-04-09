"""Recommendation generation via scenario simulation.

Recommendations are produced by:
1. Generating a finite set of candidate action scenarios.
2. Simulating each scenario with the current params.
3. Scoring each result using a multi-objective function.
4. Returning the best action with estimated deltas vs. baseline.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from app.core.models import (
    ExerciseEvent,
    MealEvent,
    Recommendation,
    UserParams,
)
from app.engine.metrics import auc_above_baseline, dip_risk, peak_glucose
from app.engine.simulator import simulate_forecast


def _score_scenario(
    peak: float,
    auc: float,
    dip: str,
    baseline: float,
) -> float:
    """Multi-objective score — lower is better.

    Combines normalised peak glucose, AUC, and dip risk.
    """
    peak_norm = (peak - baseline) / 100.0
    auc_norm = auc / 1000.0
    dip_penalty = {"low": 0.0, "medium": 0.5, "high": 1.5}[dip]
    return peak_norm + auc_norm + dip_penalty


def _simulate_scenario(
    meals: list[MealEvent],
    exercises: list[ExerciseEvent],
    params: UserParams,
    current_glucose: float,
    current_time: datetime,
    horizon_min: int,
    dt_min: int,
) -> tuple[float, float, str]:
    """Simulate a scenario and return (peak, auc, dip_risk_level)."""
    forecast = simulate_forecast(
        current_glucose=current_glucose,
        current_time=current_time,
        meals=meals,
        exercises=exercises,
        params=params,
        horizon_min=horizon_min,
        dt_min=dt_min,
    )
    peak = peak_glucose(forecast)
    auc = auc_above_baseline(forecast, params.g_base)
    dr = dip_risk(forecast, params.g_base)
    return peak, auc, dr


def _candidates(
    meals: list[MealEvent],
    exercises: list[ExerciseEvent],
    current_time: datetime,
) -> list[tuple[str, list[MealEvent], list[ExerciseEvent]]]:
    """Generate candidate action scenarios."""
    scenarios: list[tuple[str, list[MealEvent], list[ExerciseEvent]]] = []

    # Baseline
    scenarios.append(("eat_as_planned", meals, exercises))

    # Add a 15-min walk starting 20 min from now
    walk_start = current_time + timedelta(minutes=20)
    walk_event = ExerciseEvent(
        event_id="rec_walk_15",
        start_ts=walk_start,
        duration_min=15,
        intensity=0.5,
        exercise_type="walk",
        confidence=1.0,
    )
    scenarios.append(("add_walk_15_min", meals, exercises + [walk_event]))

    # Add a 20-min walk
    walk20 = ExerciseEvent(
        event_id="rec_walk_20",
        start_ts=walk_start,
        duration_min=20,
        intensity=0.5,
        exercise_type="walk",
        confidence=1.0,
    )
    scenarios.append(("add_walk_20_min", meals, exercises + [walk20]))

    if meals:
        # Reduce carbs by 25% on all meals
        reduced_meals = [
            MealEvent(
                event_id=m.event_id + "_reduced",
                ts=m.ts,
                carbs_g=m.carbs_g * 0.75,
                protein_g=m.protein_g,
                fat_g=m.fat_g,
                fiber_g=m.fiber_g,
                meal_type=m.meal_type,
                gi_proxy=m.gi_proxy,
                confidence=m.confidence,
            )
            for m in meals
        ]
        scenarios.append(("reduce_carbs_25pct", reduced_meals, exercises))

        # Delay meal by 30 min
        delayed_meals = [
            MealEvent(
                event_id=m.event_id + "_delayed",
                ts=m.ts + timedelta(minutes=30),
                carbs_g=m.carbs_g,
                protein_g=m.protein_g,
                fat_g=m.fat_g,
                fiber_g=m.fiber_g,
                meal_type=m.meal_type,
                gi_proxy=m.gi_proxy,
                confidence=m.confidence,
            )
            for m in meals
        ]
        scenarios.append(("delay_meal_30_min", delayed_meals, exercises))

        # Pre-load protein/fiber (lower GI proxy)
        preloaded_meals = [
            MealEvent(
                event_id=m.event_id + "_preload",
                ts=m.ts,
                carbs_g=m.carbs_g,
                protein_g=m.protein_g + 10.0,
                fat_g=m.fat_g,
                fiber_g=m.fiber_g + 5.0,
                meal_type=m.meal_type,
                gi_proxy=max(0.1, m.gi_proxy - 0.2),
                confidence=m.confidence,
            )
            for m in meals
        ]
        scenarios.append(("preload_protein_fiber", preloaded_meals, exercises))

    return scenarios


def generate_recommendation(
    meals: list[MealEvent],
    exercises: list[ExerciseEvent],
    params: UserParams,
    current_glucose: float,
    current_time: datetime,
    horizon_min: int = 120,
    dt_min: int = 5,
) -> Recommendation:
    """Generate the best recommendation via simulation-based scenario scoring.

    Args:
        meals: Planned meals.
        exercises: Planned exercises.
        params: User-fitted model parameters.
        current_glucose: Starting glucose (mg/dL).
        current_time: Reference time for tau computation.
        horizon_min: Forecast horizon.
        dt_min: Time step.

    Returns:
        Recommendation with best action and estimated deltas.
    """
    candidates = _candidates(meals, exercises, current_time)

    results: list[tuple[str, float, float, float, str]] = []
    for action, cand_meals, cand_exercises in candidates:
        peak, auc, dr = _simulate_scenario(
            meals=cand_meals,
            exercises=cand_exercises,
            params=params,
            current_glucose=current_glucose,
            current_time=current_time,
            horizon_min=horizon_min,
            dt_min=dt_min,
        )
        score = _score_scenario(peak, auc, dr, params.g_base)
        results.append((action, score, peak, auc, dr))

    # Sort ascending by score (lower = better)
    results.sort(key=lambda r: r[1])

    baseline_action, _, baseline_peak, baseline_auc, _ = results[0] if results else ("eat_as_planned", 0.0, current_glucose, 0.0, "low")

    # Find baseline specifically
    baseline = next(
        (r for r in results if r[0] == "eat_as_planned"),
        results[0],
    )
    baseline_peak = baseline[2]
    baseline_auc = baseline[3]

    best = results[0]
    best_action, _, best_peak, best_auc, _ = best

    peak_reduction = max(0.0, baseline_peak - best_peak)
    auc_reduction_pct = (
        max(0.0, (baseline_auc - best_auc) / baseline_auc * 100.0)
        if baseline_auc > 0.0
        else 0.0
    )

    # Confidence scales with how much better the best action is vs baseline
    score_gap = baseline[1] - best[1]
    confidence = min(1.0, max(0.4, 0.6 + score_gap * 2.0))

    return Recommendation(
        best_action=best_action,
        estimated_peak_reduction=round(peak_reduction, 2),
        estimated_auc_reduction_pct=round(auc_reduction_pct, 2),
        confidence=round(confidence, 4),
    )
