"""Preprocessing pipeline: outlier detection → interpolation → smoothing.

Returns a PreprocessResult containing cleaned readings and metadata.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from app.core.models import CGMReading
from app.preprocessing.cgm_filter import smooth_cgm
from app.preprocessing.interpolation import interpolate_gaps
from app.preprocessing.outliers import detect_outliers


@dataclass
class PreprocessResult:
    """Outcome of the CGM preprocessing pipeline."""

    readings: list[CGMReading]
    original_count: int
    cleaned_count: int
    interpolated_count: int
    flagged_outlier_indices: list[int] = field(default_factory=list)


def preprocess_cgm_readings(readings: list[CGMReading]) -> PreprocessResult:
    """Run the full preprocessing pipeline.

    Steps:
      1. Detect outliers (flagged for reference; not removed).
      2. Interpolate short gaps.
      3. Light moving-average smoothing.

    Args:
        readings: Raw CGM readings (may be unsorted).

    Returns:
        PreprocessResult with cleaned readings and statistics.
    """
    # Sort by timestamp
    sorted_readings = sorted(readings, key=lambda r: r.ts)
    original_count = len(sorted_readings)

    # Step 1: Detect outliers
    flagged = detect_outliers(sorted_readings)

    # Step 2: Interpolate gaps (on all readings, even near-outliers)
    interpolated, interp_count = interpolate_gaps(sorted_readings)

    # Step 3: Light smoothing
    smoothed = smooth_cgm(interpolated)

    return PreprocessResult(
        readings=smoothed,
        original_count=original_count,
        cleaned_count=len(smoothed),
        interpolated_count=interp_count,
        flagged_outlier_indices=flagged,
    )
