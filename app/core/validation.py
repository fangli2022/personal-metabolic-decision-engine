"""Validation helpers for core domain objects."""

from app.core.constants import (
    MAX_BASELINE_GLUCOSE,
    MAX_CONFIDENCE,
    MAX_GLUCOSE_MGDL,
    MIN_BASELINE_GLUCOSE,
    MIN_CONFIDENCE,
    MIN_GLUCOSE_MGDL,
)


def validate_glucose_range(value: float) -> float:
    """Validate plausible glucose range."""
    if not (MIN_GLUCOSE_MGDL <= value <= MAX_GLUCOSE_MGDL):
        raise ValueError(
            f"glucose must be between {MIN_GLUCOSE_MGDL} and {MAX_GLUCOSE_MGDL}"
        )
    return value


def validate_confidence(value: float) -> float:
    """Validate confidence in [0,1]."""
    if not (MIN_CONFIDENCE <= value <= MAX_CONFIDENCE):
        raise ValueError("confidence must be between 0.0 and 1.0")
    return value


def validate_baseline_glucose(value: float) -> float:
    """Validate baseline glucose."""
    if not (MIN_BASELINE_GLUCOSE <= value <= MAX_BASELINE_GLUCOSE):
        raise ValueError(
            f"g_base must be between {MIN_BASELINE_GLUCOSE} and {MAX_BASELINE_GLUCOSE}"
        )
    return value


def validate_positive(name: str, value: float, allow_zero: bool = False) -> float:
    """Validate positive numeric values."""
    if allow_zero:
        if value < 0:
            raise ValueError(f"{name} must be >= 0")
    else:
        if value <= 0:
            raise ValueError(f"{name} must be > 0")
    return value
