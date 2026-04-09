from datetime import datetime

import pytest
from pydantic import ValidationError

from app.core.models import (
    ExerciseEvent,
    ForecastRequest,
    MealEvent,
    UserParams,
)


def valid_user_params() -> UserParams:
    return UserParams(
        g_base=95.0,
        k_ins=0.018,
        k_ex=0.70,
        hepatic_base=0.04,
        abs_a=0.055,
        abs_b=0.012,
        w1=0.72,
        w2=0.28,
    )


def test_user_params_valid() -> None:
    params = valid_user_params()
    assert params.g_base == 95.0
    assert params.w1 + params.w2 == pytest.approx(1.0)


def test_user_params_invalid_abs_order() -> None:
    with pytest.raises(ValidationError):
        UserParams(
            g_base=95.0,
            k_ins=0.018,
            k_ex=0.70,
            hepatic_base=0.04,
            abs_a=0.010,
            abs_b=0.012,
            w1=0.72,
            w2=0.28,
        )


def test_user_params_invalid_weights() -> None:
    with pytest.raises(ValidationError):
        UserParams(
            g_base=95.0,
            k_ins=0.018,
            k_ex=0.70,
            hepatic_base=0.04,
            abs_a=0.055,
            abs_b=0.012,
            w1=0.80,
            w2=0.30,
        )


def test_meal_event_valid() -> None:
    meal = MealEvent(
        event_id="m1",
        ts=datetime.fromisoformat("2026-04-09T18:30:00"),
        carbs_g=45,
        protein_g=20,
        fat_g=15,
        fiber_g=8,
        gi_proxy=0.6,
        confidence=0.9,
    )
    assert meal.carbs_g == 45
    assert meal.gi_proxy == 0.6


def test_exercise_event_valid() -> None:
    exercise = ExerciseEvent(
        event_id="e1",
        start_ts=datetime.fromisoformat("2026-04-09T20:00:00"),
        duration_min=30,
        intensity=0.7,
    )
    assert exercise.duration_min == 30
    assert exercise.intensity == 0.7


def test_forecast_request_valid() -> None:
    request = ForecastRequest(
        user_id="u123",
        current_glucose=104,
        current_time=datetime.fromisoformat("2026-04-09T20:00:00"),
        meals=[],
        exercises=[],
        params=valid_user_params(),
    )
    assert request.horizon_min == 120
    assert request.dt_min == 5


def test_forecast_request_invalid_glucose() -> None:
    with pytest.raises(ValidationError):
        ForecastRequest(
            user_id="u123",
            current_glucose=500,
            current_time=datetime.fromisoformat("2026-04-09T20:00:00"),
            meals=[],
            exercises=[],
            params=valid_user_params(),
        )
