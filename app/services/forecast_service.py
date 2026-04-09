"""Forecast service — orchestrates simulation, metrics, archetypes, confidence."""

from __future__ import annotations

from app.core.models import (
    ForecastBand,
    ForecastPoint,
    ForecastRequest,
    ForecastResponse,
    ForecastSummary,
)
from app.engine.archetypes import build_archetypes
from app.engine.confidence import (
    combine_confidence,
    event_confidence_score,
)
from app.engine.diagnostics import build_forecast_diagnostics
from app.engine.metrics import build_forecast_summary
from app.engine.recommendation import generate_recommendation
from app.engine.simulator import compute_forecast_bands, simulate_forecast


def run_forecast(request: ForecastRequest) -> ForecastResponse:
    """Execute a full forecast pipeline.

    Steps:
      1. Simulate glucose trajectory.
      2. Compute summary metrics.
      3. Generate recommendation via scenario comparison.
      4. Label archetypes.
      5. Compute model confidence.
      6. Build prediction bands.
      7. Assemble and return ForecastResponse.

    Args:
        request: Validated ForecastRequest.

    Returns:
        ForecastResponse with all required fields populated.
    """
    # 1. Simulate
    forecast = simulate_forecast(
        current_glucose=request.current_glucose,
        current_time=request.current_time,
        meals=request.meals,
        exercises=request.exercises,
        params=request.params,
        horizon_min=request.horizon_min,
        dt_min=request.dt_min,
    )

    # 2. Summary metrics
    summary_dict = build_forecast_summary(forecast, request.params.g_base)
    summary = ForecastSummary(**summary_dict)

    # 3. Recommendation
    recommendation = generate_recommendation(
        meals=request.meals,
        exercises=request.exercises,
        params=request.params,
        current_glucose=request.current_glucose,
        current_time=request.current_time,
        horizon_min=request.horizon_min,
        dt_min=request.dt_min,
    )

    # 4. Archetypes
    archetypes = build_archetypes(request.params, forecast)

    # 5. Model confidence (event-only scoring for forecasts — no fit data)
    event_conf = event_confidence_score(request.meals, request.exercises)
    model_confidence = combine_confidence(
        event_conf=event_conf,
        data_quality=1.0,   # No preprocessing for forecast path
        fit_quality=0.7,    # Assume moderate fit quality (no fit report available)
        horizon_min=request.horizon_min,
    )

    # 6. Prediction bands
    raw_bands = compute_forecast_bands(forecast, model_confidence)
    forecast_bands = [ForecastBand(**b) for b in raw_bands]

    # 7. Diagnostics
    diagnostics = build_forecast_diagnostics(
        model_confidence=model_confidence,
        n_meals=len(request.meals),
        n_exercises=len(request.exercises),
        horizon_min=request.horizon_min,
        dt_min=request.dt_min,
    )

    return ForecastResponse(
        forecast=forecast,
        forecast_bands=forecast_bands,
        summary=summary,
        recommendation=recommendation,
        archetypes=archetypes,
        model_confidence=model_confidence,
        diagnostics=diagnostics,
    )
