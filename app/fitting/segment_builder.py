"""Build event-centred historical segments for parameter fitting.

Each segment captures a window of CGM data around a meal or exercise event.
Segments are used as the fitting targets for the optimizer.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import timedelta

from app.core.models import CGMReading, ExerciseEvent, FitParamsRequest, MealEvent

# Window around meal: from meal start to 3 hours after
MEAL_WINDOW_BEFORE_MIN = 0
MEAL_WINDOW_AFTER_MIN = 180

# Window around exercise: from 10 min before to 1 hour after
EXERCISE_WINDOW_BEFORE_MIN = 10
EXERCISE_WINDOW_AFTER_MIN = 60

# Minimum number of CGM points to build a valid segment
MIN_SEGMENT_POINTS = 4


@dataclass
class FitSegment:
    """A time window of CGM data associated with one or more events."""

    segment_id: str
    segment_type: str  # "meal" | "exercise" | "combined"
    cgm_readings: list[CGMReading]
    meal_events: list[MealEvent] = field(default_factory=list)
    exercise_events: list[ExerciseEvent] = field(default_factory=list)


def _readings_in_window(
    readings: list[CGMReading],
    start,
    end,
) -> list[CGMReading]:
    """Return readings whose timestamps fall within [start, end]."""
    return [r for r in readings if start <= r.ts <= end]


def _build_meal_segments(request: FitParamsRequest) -> list[FitSegment]:
    segments: list[FitSegment] = []
    for i, meal in enumerate(request.meal_events):
        window_start = meal.ts - timedelta(minutes=MEAL_WINDOW_BEFORE_MIN)
        window_end = meal.ts + timedelta(minutes=MEAL_WINDOW_AFTER_MIN)
        readings = _readings_in_window(request.cgm_readings, window_start, window_end)
        if len(readings) < MIN_SEGMENT_POINTS:
            continue
        segments.append(
            FitSegment(
                segment_id=f"meal_{i}",
                segment_type="meal",
                cgm_readings=readings,
                meal_events=[meal],
                exercise_events=[],
            )
        )
    return segments


def _build_exercise_segments(request: FitParamsRequest) -> list[FitSegment]:
    segments: list[FitSegment] = []
    for i, ex in enumerate(request.exercise_events):
        window_start = ex.start_ts - timedelta(minutes=EXERCISE_WINDOW_BEFORE_MIN)
        window_end = ex.start_ts + timedelta(
            minutes=ex.duration_min + EXERCISE_WINDOW_AFTER_MIN
        )
        readings = _readings_in_window(request.cgm_readings, window_start, window_end)
        if len(readings) < MIN_SEGMENT_POINTS:
            continue
        segments.append(
            FitSegment(
                segment_id=f"exercise_{i}",
                segment_type="exercise",
                cgm_readings=readings,
                meal_events=[],
                exercise_events=[ex],
            )
        )
    return segments


def _fallback_segment(request: FitParamsRequest) -> list[FitSegment]:
    """If no event-based segments exist, use all CGM data as one segment."""
    if len(request.cgm_readings) < MIN_SEGMENT_POINTS:
        return []
    return [
        FitSegment(
            segment_id="full_trace",
            segment_type="meal",
            cgm_readings=list(request.cgm_readings),
            meal_events=list(request.meal_events),
            exercise_events=list(request.exercise_events),
        )
    ]


def build_fit_segments(request: FitParamsRequest) -> list[FitSegment]:
    """Build all fitting segments from the request.

    Tries meal- and exercise-centred windows. Falls back to the full trace
    if no event-based segments have enough data.
    """
    segments: list[FitSegment] = []
    segments.extend(_build_meal_segments(request))
    segments.extend(_build_exercise_segments(request))

    if not segments:
        segments = _fallback_segment(request)

    return segments
