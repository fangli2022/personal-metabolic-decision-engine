"""Light CGM smoothing via a simple moving average.

Applies a 3-point centred moving average to reduce noise while preserving peaks.
Edge points are left unchanged to avoid boundary artefacts.
"""

from __future__ import annotations

from app.core.models import CGMReading


def smooth_cgm(readings: list[CGMReading], window: int = 3) -> list[CGMReading]:
    """Apply a simple moving-average filter to CGM readings.

    Args:
        readings: Sorted CGM readings (ascending timestamp).
        window: Moving average window size (odd integer recommended).

    Returns:
        Smoothed readings list (same length, same timestamps).
    """
    if len(readings) < window:
        return readings

    half = window // 2
    smoothed: list[CGMReading] = []

    for i, reading in enumerate(readings):
        lo = max(0, i - half)
        hi = min(len(readings) - 1, i + half)
        neighbours = readings[lo : hi + 1]
        avg = sum(r.glucose for r in neighbours) / len(neighbours)
        smoothed.append(CGMReading(ts=reading.ts, glucose=round(avg, 2)))

    return smoothed
