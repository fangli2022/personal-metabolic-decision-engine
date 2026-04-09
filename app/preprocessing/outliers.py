"""Outlier detection for CGM readings.

Uses a simple rate-of-change threshold: a reading is flagged if the absolute
glucose change per minute exceeds MAX_RATE_MGDL_PER_MIN (physiologically
implausible for typical glucose dynamics).

Flagged readings are reported but not removed — the caller decides how to
handle them (e.g., exclude from fitting).
"""

from __future__ import annotations

MAX_RATE_MGDL_PER_MIN = 5.0  # mg/dL per minute — max physiological rate


def detect_outliers(readings: list) -> list[int]:
    """Return indices of readings with implausible rate-of-change.

    Args:
        readings: Sorted CGMReading list (ascending timestamp).

    Returns:
        List of 0-based indices that are suspected outliers.
    """
    if len(readings) < 2:
        return []

    flagged: list[int] = []

    for i in range(1, len(readings)):
        prev = readings[i - 1]
        curr = readings[i]
        gap_min = (curr.ts - prev.ts).total_seconds() / 60.0
        if gap_min <= 0:
            flagged.append(i)
            continue
        rate = abs(curr.glucose - prev.glucose) / gap_min
        if rate > MAX_RATE_MGDL_PER_MIN:
            flagged.append(i)

    return flagged
