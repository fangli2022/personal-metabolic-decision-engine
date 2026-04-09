"""Linear interpolation for short CGM gaps.

Gaps up to MAX_INTERPOLATION_GAP_MIN are filled via linear interpolation.
Larger gaps are flagged but left as-is (no extrapolation).
"""

from __future__ import annotations

from datetime import timedelta

from app.core.models import CGMReading

MAX_INTERPOLATION_GAP_MIN = 20  # minutes
TARGET_INTERVAL_MIN = 5         # expected CGM sample interval


def interpolate_gaps(
    readings: list[CGMReading],
    max_gap_min: int = MAX_INTERPOLATION_GAP_MIN,
    target_interval_min: int = TARGET_INTERVAL_MIN,
) -> tuple[list[CGMReading], int]:
    """Fill short gaps with linearly interpolated points.

    Args:
        readings: Sorted CGM readings (ascending timestamp).
        max_gap_min: Maximum gap to fill (larger gaps are skipped).
        target_interval_min: Expected spacing between readings.

    Returns:
        Tuple of (filled readings, count of interpolated points added).
    """
    if len(readings) < 2:
        return readings, 0

    filled: list[CGMReading] = [readings[0]]
    interpolated_count = 0

    for i in range(1, len(readings)):
        prev = readings[i - 1]
        curr = readings[i]

        gap_min = (curr.ts - prev.ts).total_seconds() / 60.0

        if target_interval_min < gap_min <= max_gap_min:
            # Insert interpolated points
            n_steps = int(round(gap_min / target_interval_min))
            for step in range(1, n_steps):
                frac = step / n_steps
                ts_interp = prev.ts + timedelta(minutes=step * target_interval_min)
                glucose_interp = prev.glucose + frac * (curr.glucose - prev.glucose)
                filled.append(CGMReading(ts=ts_interp, glucose=round(glucose_interp, 2)))
                interpolated_count += 1

        filled.append(curr)

    return filled, interpolated_count
