from fastapi.testclient import TestClient

from app.api.main import app

client = TestClient(app)


def _payload() -> dict:
    return {
        "user_id": "u123",
        "cgm_readings": [
            {"ts": "2026-04-09T08:00:00", "glucose": 96.0},
            {"ts": "2026-04-09T08:05:00", "glucose": 98.0},
            {"ts": "2026-04-09T08:10:00", "glucose": 103.0},
            {"ts": "2026-04-09T08:15:00", "glucose": 110.0},
            {"ts": "2026-04-09T08:20:00", "glucose": 107.0},
            {"ts": "2026-04-09T08:25:00", "glucose": 101.0},
        ],
        "meal_events": [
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
        "exercise_events": [
            {
                "event_id": "e1",
                "start_ts": "2026-04-09T09:00:00",
                "duration_min": 20,
                "intensity": 0.6,
                "exercise_type": "walk",
                "confidence": 0.9,
            }
        ],
    }


def test_fit_params_endpoint() -> None:
    response = client.post("/v1/fit-params", json=_payload())
    assert response.status_code == 200
    body = response.json()
    assert "params" in body
    assert "fit_report" in body
    assert "diagnostics" in body
    assert "confidence" in body["diagnostics"]
    assert "backtesting" in body["diagnostics"]
    assert "calibration_report" in body["diagnostics"]["backtesting"]
    assert body["fit_report"]["constraints_satisfied"] is True
