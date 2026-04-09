"""Forecast API routes."""

from __future__ import annotations

from fastapi import APIRouter

from app.core.models import ForecastRequest, ForecastResponse
from app.services.forecast_service import run_forecast

router = APIRouter()


@router.post("/v1/forecast", response_model=ForecastResponse)
def forecast(request: ForecastRequest) -> ForecastResponse:
    """Run a glucose forecast simulation.

    Returns forecast trajectory, summary metrics, recommendation,
    archetypes, model confidence, and prediction bands.
    """
    return run_forecast(request)
