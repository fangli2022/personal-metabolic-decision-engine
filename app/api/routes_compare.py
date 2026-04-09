"""Scenario comparison API routes."""

from __future__ import annotations

from fastapi import APIRouter

from app.core.models import (
    ScenarioCompareRequest,
    ScenarioCompareResponse,
    ScenarioCompareWithRecommendationResponse,
)
from app.services.compare_service import (
    run_scenario_compare,
    run_scenario_compare_with_recommendation,
)

router = APIRouter()


@router.post("/v1/scenario-compare", response_model=ScenarioCompareResponse)
def scenario_compare(request: ScenarioCompareRequest) -> ScenarioCompareResponse:
    """Simulate and rank multiple glucose scenarios.

    Returns ranked scenarios with peak, AUC, and dip-risk deltas.
    """
    return run_scenario_compare(request)


@router.post(
    "/v1/scenario-compare-with-recommendation",
    response_model=ScenarioCompareWithRecommendationResponse,
)
def scenario_compare_with_recommendation(
    request: ScenarioCompareRequest,
) -> ScenarioCompareWithRecommendationResponse:
    """Simulate, rank scenarios, and produce a top recommendation.

    Returns ranked scenarios plus a Recommendation derived from the best scenario.
    """
    return run_scenario_compare_with_recommendation(request)
