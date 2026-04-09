"""Model confidence scoring.

Confidence is a composite score in [0, 1] that reflects:
  - event_conf:    confidence in reported meal/exercise events
  - data_quality:  quality of CGM input data
  - fit_quality:   how well the model fit historical data
  - horizon_pen:   penalty for longer forecast horizons
"""

from __future__ import annotations

from app.core.models import ExerciseEvent, MealEvent


def event_confidence_score(
    meals: list[MealEvent],
    exercises: list[ExerciseEvent],
) -> float:
    """Average confidence across all reported events.

    Returns 1.0 when there are no events (no uncertainty from events).
    """
    all_conf = [m.confidence for m in meals] + [e.confidence for e in exercises]
    if not all_conf:
        return 1.0
    return sum(all_conf) / len(all_conf)


def data_quality_score(
    original_count: int,
    cleaned_count: int,
    interpolated_count: int,
    flagged_outlier_count: int,
) -> float:
    """Score data quality based on cleaning statistics.

    Penalises interpolation and outlier removal relative to original size.
    """
    if original_count <= 0:
        return 0.5

    interpolated_frac = interpolated_count / original_count
    outlier_frac = flagged_outlier_count / original_count

    # Start from 1.0 and apply penalties
    score = 1.0
    score -= 0.3 * interpolated_frac  # interpolated points reduce trust
    score -= 0.4 * outlier_frac       # outliers reduce trust more
    return max(0.1, min(1.0, score))


def fit_quality_score(
    rmse: float,
    peak_error_median: float,
    peak_time_error_median_min: int,
    segments_used: int,
) -> float:
    """Score fit quality from optimizer output.

    Lower RMSE and peak errors → higher score.
    More segments → slightly more trust.
    """
    # Normalise RMSE: < 5 mg/dL excellent, > 20 poor
    rmse_score = max(0.0, 1.0 - rmse / 25.0)
    # Peak error: < 5 mg/dL excellent, > 20 poor
    peak_score = max(0.0, 1.0 - peak_error_median / 20.0)
    # Peak time error: < 10 min good, > 30 min poor
    time_score = max(0.0, 1.0 - peak_time_error_median_min / 40.0)
    # Segments: more segments = slightly more trust (saturates at 5)
    seg_bonus = min(1.0, segments_used / 5.0) * 0.1

    raw = 0.4 * rmse_score + 0.35 * peak_score + 0.25 * time_score + seg_bonus
    return max(0.0, min(1.0, raw))


def horizon_penalty(horizon_min: int) -> float:
    """Confidence decreases slightly for longer horizons.

    Returns a multiplier in (0, 1].
    """
    # Linear decay: 120 min → 0.9, 240 min → 0.8
    return max(0.6, 1.0 - 0.001 * horizon_min)


def combine_confidence(
    event_conf: float,
    data_quality: float,
    fit_quality: float,
    horizon_min: int = 120,
) -> float:
    """Compute composite model confidence score.

    Weighted geometric blend of all sub-scores with horizon penalty.
    """
    base = (
        0.25 * event_conf
        + 0.30 * data_quality
        + 0.45 * fit_quality
    )
    return round(max(0.0, min(1.0, base * horizon_penalty(horizon_min))), 4)
