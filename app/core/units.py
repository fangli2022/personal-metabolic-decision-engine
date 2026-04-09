"""Unit conversion helpers — all internal units are mg/dL and minutes."""

from __future__ import annotations


def mmol_to_mgdl(value: float) -> float:
    """Convert mmol/L to mg/dL."""
    return value * 18.0182


def mgdl_to_mmol(value: float) -> float:
    """Convert mg/dL to mmol/L."""
    return value / 18.0182


def seconds_to_minutes(value: float) -> float:
    """Convert seconds to minutes."""
    return value / 60.0


def minutes_to_seconds(value: float) -> float:
    """Convert minutes to seconds."""
    return value * 60.0
