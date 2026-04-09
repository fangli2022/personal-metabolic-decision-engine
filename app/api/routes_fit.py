"""Fit-params API routes."""

from __future__ import annotations

from fastapi import APIRouter

from app.core.models import FitParamsRequest, FitParamsResponse
from app.services.fit_service import run_fit_params

router = APIRouter()


@router.post("/v1/fit-params", response_model=FitParamsResponse)
def fit_params(request: FitParamsRequest) -> FitParamsResponse:
    """Fit user-specific model parameters from historical CGM + event data.

    Returns fitted UserParams, fit quality report, and diagnostics including
    preprocessing stats, backtesting replay, and calibration report.
    """
    return run_fit_params(request)
