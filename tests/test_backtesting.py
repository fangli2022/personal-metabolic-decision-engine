from app.backtesting.calibration import build_calibration_report
from app.backtesting.harness import replay_backtest
from app.core.models import FitParamsRequest, UserParams


def _request() -> FitParamsRequest:
    return FitParamsRequest(
        user_id="u123",
        cgm_readings=[
            {"ts": "2026-04-09T08:00:00", "glucose": 95.0},
            {"ts": "2026-04-09T08:05:00", "glucose": 100.0},
            {"ts": "2026-04-09T08:10:00", "glucose": 108.0},
            {"ts": "2026-04-09T08:15:00", "glucose": 116.0},
            {"ts": "2026-04-09T08:20:00", "glucose": 113.0},
            {"ts": "2026-04-09T08:25:00", "glucose": 106.0},
            {"ts": "2026-04-09T08:30:00", "glucose": 100.0},
            {"ts": "2026-04-09T08:35:00", "glucose": 97.0},
            {"ts": "2026-04-09T08:40:00", "glucose": 95.0},
        ],
        meal_events=[
            {
                "event_id": "m1",
                "ts": "2026-04-09T08:00:00",
                "carbs_g": 35.0,
                "protein_g": 12.0,
                "fat_g": 4.0,
                "fiber_g": 3.0,
                "meal_type": "breakfast",
                "gi_proxy": 0.7,
                "confidence": 0.9,
            }
        ],
        exercise_events=[],
    )


def _params() -> UserParams:
    return UserParams(
        g_base=95.0,
        k_ins=0.018,
        k_ex=0.60,
        hepatic_base=0.04,
        abs_a=0.055,
        abs_b=0.012,
        w1=0.72,
        w2=0.28,
    )


def test_replay_backtest_returns_results() -> None:
    results = replay_backtest(_request(), _params())
    assert len(results) >= 1
    assert results[0].rmse >= 0.0
    assert results[0].peak_error >= 0.0


def test_build_calibration_report() -> None:
    results = replay_backtest(_request(), _params())
    report = build_calibration_report(results)
    assert report["n_segments"] >= 1
    assert "overall" in report
    assert "by_segment_type" in report
    assert "calibration_bins" in report
