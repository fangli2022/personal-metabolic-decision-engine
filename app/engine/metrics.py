"""Forecast summary metrics.

All functions accept a list[ForecastPoint] and return scalar values.
Units: glucose in mg/dL, time in minutes.
"""

from __future__ import annotations

from typing import Optional

from app.core.models import ForecastPoint, RiskLevel


def peak_glucose(forecast: list[ForecastPoint]) -> float:
    """Maximum glucose value in the forecast."""
    return max(p.glucose for p in forecast)


def peak_time_min(forecast: list[ForecastPoint]) -> int:
    """Time (minutes) at which peak glucose occurs."""
    return max(forecast, key=lambda p: p.glucose).t_min


def nadir_glucose(forecast: list[ForecastPoint]) -> float:
    """Minimum glucose value in the forecast."""
    return min(p.glucose for p in forecast)


def nadir_time_min(forecast: list[ForecastPoint]) -> int:
    """Time (minutes) at which nadir glucose occurs."""
    return min(forecast, key=lambda p: p.glucose).t_min


def auc_above_baseline(forecast: list[ForecastPoint], baseline: float) -> float:
    """Area under forecast curve above baseline (trapezoidal integration).

    Returns mg/dL * minutes.
    """
    if len(forecast) < 2:
        return 0.0

    auc = 0.0
    for i in range(1, len(forecast)):
        dt = forecast[i].t_min - forecast[i - 1].t_min
        g1 = max(0.0, forecast[i - 1].glucose - baseline)
        g2 = max(0.0, forecast[i].glucose - baseline)
        auc += 0.5 * (g1 + g2) * dt
    return auc


def time_to_baseline(
    forecast: list[ForecastPoint],
    baseline: float,
    threshold: float = 5.0,
) -> Optional[int]:
    """Return the first time (after peak) when glucose falls within threshold of baseline.

    Returns None if glucose never returns to near-baseline within the horizon.
    """
    pk_t = peak_time_min(forecast)
    for p in forecast:
        if p.t_min > pk_t and p.glucose <= baseline + threshold:
            return p.t_min
    return None


def dip_risk(forecast: list[ForecastPoint], baseline: float) -> RiskLevel:
    """Classify risk of hypoglycaemic dip based on nadir.

    - high:   nadir < baseline - 20 mg/dL
    - medium: nadir < baseline - 10 mg/dL
    - low:    otherwise
    """
    nadir = nadir_glucose(forecast)
    if nadir < baseline - 20.0:
        return "high"
    if nadir < baseline - 10.0:
        return "medium"
    return "low"


def prolonged_elevation_risk(
    forecast: list[ForecastPoint],
    baseline: float,
    elevation_threshold: float = 20.0,
    medium_minutes: int = 60,
    high_minutes: int = 90,
) -> RiskLevel:
    """Classify risk of prolonged glucose elevation.

    - high:   glucose > baseline + elevation_threshold for >= high_minutes
    - medium: glucose > baseline + elevation_threshold for >= medium_minutes
    - low:    otherwise
    """
    elevated_minutes = 0
    for i in range(1, len(forecast)):
        if forecast[i].glucose > baseline + elevation_threshold:
            elevated_minutes += forecast[i].t_min - forecast[i - 1].t_min

    if elevated_minutes >= high_minutes:
        return "high"
    if elevated_minutes >= medium_minutes:
        return "medium"
    return "low"


def build_forecast_summary(forecast: list[ForecastPoint], baseline: float) -> dict:
    """Compute and return all summary metrics as a dict."""
    return {
        "peak_glucose": peak_glucose(forecast),
        "peak_time_min": peak_time_min(forecast),
        "nadir_glucose": nadir_glucose(forecast),
        "nadir_time_min": nadir_time_min(forecast),
        "auc_above_baseline": auc_above_baseline(forecast, baseline),
        "time_to_baseline_min": time_to_baseline(forecast, baseline),
        "dip_risk": dip_risk(forecast, baseline),
        "prolonged_elevation_risk": prolonged_elevation_risk(forecast, baseline),
    }
