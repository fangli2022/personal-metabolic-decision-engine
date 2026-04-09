"""Scenario comparison service.

Simulates each user-provided scenario, scores it, ranks them,
and optionally generates a recommendation from the winner.
"""

from __future__ import annotations

from datetime import timedelta

from app.core.models import (
    MealEvent,
    ExerciseEvent,
    RankedScenario,
    Recommendation,
    ScenarioCompareRequest,
    ScenarioCompareResponse,
    ScenarioCompareWithRecommendationResponse,
    ScenarioInput,
)
from app.engine.metrics import auc_above_baseline, dip_risk, peak_glucose
from app.engine.simulator import simulate_forecast


def _apply_meal_adjustment(meals: list[MealEvent], adj) -> list[MealEvent]:
    """Return adjusted meal list according to MealAdjustment."""
    if adj is None:
        return meals
    result = []
    for m in meals:
        new_ts = m.ts + timedelta(minutes=adj.time_shift_min)
        carbs = m.carbs_g * adj.carb_scale
        protein = m.protein_g + (10.0 if adj.preload_protein_fiber else 0.0)
        fiber = m.fiber_g + (5.0 if adj.preload_protein_fiber else 0.0)
        gi = max(0.1, m.gi_proxy - 0.1) if adj.preload_protein_fiber else m.gi_proxy
        result.append(
            MealEvent(
                event_id=m.event_id + "_adj",
                ts=new_ts,
                carbs_g=carbs,
                protein_g=protein,
                fat_g=m.fat_g,
                fiber_g=fiber,
                meal_type=m.meal_type,
                gi_proxy=gi,
                confidence=m.confidence,
            )
        )
    return result


def _apply_exercise_adjustment(
    exercises: list[ExerciseEvent],
    adj,
    current_time,
) -> list[ExerciseEvent]:
    """Return adjusted exercise list according to ExerciseAdjustment."""
    if adj is None:
        return exercises
    result = list(exercises)
    if adj.add_walk_duration_min > 0:
        walk_start = current_time + timedelta(minutes=adj.start_offset_min)
        result.append(
            ExerciseEvent(
                event_id="walk_added",
                start_ts=walk_start,
                duration_min=adj.add_walk_duration_min,
                intensity=adj.intensity,
                exercise_type="walk",
                confidence=1.0,
            )
        )
    return result


def _score(peak: float, auc: float, dr: str, baseline: float) -> float:
    """Composite scenario score — lower is better."""
    peak_norm = (peak - baseline) / 100.0
    auc_norm = auc / 1000.0
    dip_pen = {"low": 0.0, "medium": 0.5, "high": 1.5}[dr]
    return peak_norm + auc_norm + dip_pen


def _simulate_scenario(
    scenario: ScenarioInput,
    request: ScenarioCompareRequest,
    horizon_min: int = 120,
    dt_min: int = 5,
) -> RankedScenario:
    """Simulate one scenario and return a RankedScenario."""
    meals = _apply_meal_adjustment(request.base_meals, scenario.meal_adjustment)
    exercises = _apply_exercise_adjustment(
        request.base_exercises, scenario.exercise_adjustment, request.current_time
    )

    forecast = simulate_forecast(
        current_glucose=request.current_glucose,
        current_time=request.current_time,
        meals=meals,
        exercises=exercises,
        params=request.params,
        horizon_min=horizon_min,
        dt_min=dt_min,
    )

    peak = peak_glucose(forecast)
    auc = auc_above_baseline(forecast, request.params.g_base)
    dr = dip_risk(forecast, request.params.g_base)
    score = _score(peak, auc, dr, request.params.g_base)

    return RankedScenario(
        scenario_id=scenario.scenario_id,
        score=round(score, 6),
        peak_glucose=round(peak, 2),
        auc_above_baseline=round(auc, 2),
        dip_risk=dr,
    )


def run_scenario_compare(request: ScenarioCompareRequest) -> ScenarioCompareResponse:
    """Simulate and rank all requested scenarios.

    Args:
        request: ScenarioCompareRequest with base inputs and scenario list.

    Returns:
        ScenarioCompareResponse with ranked scenarios.
    """
    ranked = [_simulate_scenario(s, request) for s in request.scenarios]
    ranked.sort(key=lambda r: r.score)
    best_id = ranked[0].scenario_id if ranked else ""

    return ScenarioCompareResponse(
        ranked_scenarios=ranked,
        best_scenario_id=best_id,
    )


def run_scenario_compare_with_recommendation(
    request: ScenarioCompareRequest,
) -> ScenarioCompareWithRecommendationResponse:
    """Simulate, rank, and produce a Recommendation from the best scenario."""
    compare = run_scenario_compare(request)
    best = compare.ranked_scenarios[0] if compare.ranked_scenarios else None

    if best is None:
        recommendation = Recommendation(
            best_action="no_action",
            estimated_peak_reduction=0.0,
            estimated_auc_reduction_pct=0.0,
            confidence=0.5,
        )
    else:
        # Find baseline scenario (first in user list, or score 0 action)
        baseline_candidates = [r for r in compare.ranked_scenarios if r.scenario_id == "baseline"]
        if not baseline_candidates:
            baseline_candidates = compare.ranked_scenarios[-1:]  # worst as baseline

        baseline = baseline_candidates[0] if baseline_candidates else best

        peak_reduction = max(0.0, baseline.peak_glucose - best.peak_glucose)
        auc_reduction_pct = (
            max(0.0, (baseline.auc_above_baseline - best.auc_above_baseline) / baseline.auc_above_baseline * 100.0)
            if baseline.auc_above_baseline > 0.0
            else 0.0
        )
        score_gap = baseline.score - best.score
        confidence = min(1.0, max(0.4, 0.6 + score_gap * 2.0))

        recommendation = Recommendation(
            best_action=best.scenario_id,
            estimated_peak_reduction=round(peak_reduction, 2),
            estimated_auc_reduction_pct=round(auc_reduction_pct, 2),
            confidence=round(confidence, 4),
        )

    return ScenarioCompareWithRecommendationResponse(
        ranked_scenarios=compare.ranked_scenarios,
        best_scenario_id=compare.best_scenario_id,
        recommendation=recommendation,
    )
