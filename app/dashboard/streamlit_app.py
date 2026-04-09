"""Streamlit evaluation dashboard for Personal Metabolic Decision Engine v1."""

from __future__ import annotations

import json
from dataclasses import asdict, is_dataclass
from typing import Any

import pandas as pd
import requests
import streamlit as st


API_BASE_DEFAULT = "http://127.0.0.1:8000"


def _default_forecast_payload() -> dict[str, Any]:
    return {
        "user_id": "demo_user",
        "current_glucose": 104.0,
        "current_time": "2026-04-09T18:30:00",
        "meals": [
            {
                "event_id": "m1",
                "ts": "2026-04-09T18:30:00",
                "carbs_g": 55.0,
                "protein_g": 15.0,
                "fat_g": 8.0,
                "fiber_g": 4.0,
                "meal_type": "dinner",
                "gi_proxy": 0.75,
                "confidence": 0.9,
            }
        ],
        "exercises": [],
        "params": {
            "g_base": 95.0,
            "k_ins": 0.018,
            "k_ex": 0.70,
            "hepatic_base": 0.04,
            "abs_a": 0.055,
            "abs_b": 0.012,
            "w1": 0.72,
            "w2": 0.28,
            "k_fat_delay": 0.0,
            "k_fiber_blunt": 0.0,
            "k_protein_smooth": 0.0,
        },
        "horizon_min": 120,
        "dt_min": 5,
    }


def _default_fit_payload() -> dict[str, Any]:
    return {
        "user_id": "demo_user",
        "cgm_readings": [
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


def _default_compare_payload() -> dict[str, Any]:
    return {
        "user_id": "demo_user",
        "current_glucose": 104.0,
        "current_time": "2026-04-09T18:30:00",
        "base_meals": [
            {
                "event_id": "m1",
                "ts": "2026-04-09T18:30:00",
                "carbs_g": 55.0,
                "protein_g": 15.0,
                "fat_g": 8.0,
                "fiber_g": 4.0,
                "meal_type": "dinner",
                "gi_proxy": 0.75,
                "confidence": 0.9,
            }
        ],
        "base_exercises": [],
        "params": {
            "g_base": 95.0,
            "k_ins": 0.018,
            "k_ex": 0.70,
            "hepatic_base": 0.04,
            "abs_a": 0.055,
            "abs_b": 0.012,
            "w1": 0.72,
            "w2": 0.28,
            "k_fat_delay": 0.0,
            "k_fiber_blunt": 0.0,
            "k_protein_smooth": 0.0,
        },
        "scenarios": [
            {"scenario_id": "baseline"},
            {
                "scenario_id": "walk_15_min_in_20",
                "exercise_adjustment": {
                    "add_walk_duration_min": 15,
                    "start_offset_min": 20,
                    "intensity": 0.5,
                },
            },
        ],
    }


def _to_serializable(obj: Any) -> Any:
    if is_dataclass(obj):
        return asdict(obj)
    if isinstance(obj, dict):
        return {k: _to_serializable(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_to_serializable(v) for v in obj]
    return obj


def _post_json(api_base: str, path: str, payload: dict[str, Any]) -> dict[str, Any]:
    response = requests.post(f"{api_base}{path}", json=payload, timeout=30)
    response.raise_for_status()
    return response.json()


def _forecast_dataframe(forecast: list[dict[str, Any]], bands: list[dict[str, Any]]) -> pd.DataFrame:
    band_map = {row["t_min"]: row for row in bands}
    rows = []
    for point in forecast:
        band = band_map.get(point["t_min"], {})
        rows.append(
            {
                "t_min": point["t_min"],
                "glucose": point["glucose"],
                "lower_glucose": band.get("lower_glucose", point["glucose"]),
                "upper_glucose": band.get("upper_glucose", point["glucose"]),
            }
        )
    return pd.DataFrame(rows)


def render_forecast_tab(api_base: str) -> None:
    st.subheader("Forecast")
    payload = st.text_area(
        "Forecast request JSON",
        value=json.dumps(_default_forecast_payload(), indent=2),
        height=420,
        key="forecast_payload",
    )
    if st.button("Run forecast", key="run_forecast"):
        try:
            body = _post_json(api_base, "/v1/forecast", json.loads(payload))
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Peak", round(body["summary"]["peak_glucose"], 2))
            c2.metric("Peak Time", f'{body["summary"]["peak_time_min"]} min')
            c3.metric("Model Confidence", round(body["model_confidence"], 2))
            c4.metric("Dip Risk", body["summary"]["dip_risk"])

            df = _forecast_dataframe(body["forecast"], body.get("forecast_bands", []))
            st.line_chart(df.set_index("t_min")[["glucose", "lower_glucose", "upper_glucose"]])

            st.markdown("**Recommendation**")
            st.json(body["recommendation"])

            st.markdown("**Diagnostics**")
            st.json(body.get("diagnostics", {}))

            st.markdown("**Raw response**")
            st.json(body)
        except Exception as exc:
            st.error(f"Forecast failed: {exc}")


def render_compare_tab(api_base: str) -> None:
    st.subheader("Scenario Compare")
    payload = st.text_area(
        "Compare request JSON",
        value=json.dumps(_default_compare_payload(), indent=2),
        height=420,
        key="compare_payload",
    )
    if st.button("Run compare", key="run_compare"):
        try:
            body = _post_json(api_base, "/v1/scenario-compare-with-recommendation", json.loads(payload))
            ranked = pd.DataFrame(body["ranked_scenarios"])
            if not ranked.empty:
                st.dataframe(ranked, use_container_width=True)
            st.markdown("**Recommendation**")
            st.json(body["recommendation"])
            st.markdown("**Raw response**")
            st.json(body)
        except Exception as exc:
            st.error(f"Scenario compare failed: {exc}")


def render_fit_tab(api_base: str) -> None:
    st.subheader("Fit + Calibration")
    payload = st.text_area(
        "Fit request JSON",
        value=json.dumps(_default_fit_payload(), indent=2),
        height=420,
        key="fit_payload",
    )
    if st.button("Run fit", key="run_fit"):
        try:
            body = _post_json(api_base, "/v1/fit-params", json.loads(payload))
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("RMSE", round(body["fit_report"]["rmse"], 3))
            c2.metric("Segments", body["fit_report"]["segments_used"])
            c3.metric("Peak Error", round(body["fit_report"]["peak_error_median"], 3))
            c4.metric("Peak Time Error", body["fit_report"]["peak_time_error_median_min"])

            st.markdown("**Fitted Parameters**")
            params_df = pd.DataFrame([body["params"]]).T.reset_index()
            params_df.columns = ["parameter", "value"]
            st.dataframe(params_df, use_container_width=True)

            diagnostics = body.get("diagnostics", {})
            backtesting = diagnostics.get("backtesting", {})
            segments = backtesting.get("segments", [])
            calibration = backtesting.get("calibration_report", {})

            if segments:
                st.markdown("**Replay Segments**")
                st.dataframe(pd.DataFrame(segments), use_container_width=True)

            if calibration:
                st.markdown("**Calibration Report**")
                overall = calibration.get("overall", {})
                if overall:
                    st.json(overall)
                bins = calibration.get("calibration_bins", [])
                if bins:
                    bins_df = pd.DataFrame(bins)
                    st.dataframe(bins_df, use_container_width=True)
                    chart_df = bins_df.copy()
                    chart_df = chart_df.set_index("predicted_peak_bin")[["mean_predicted_peak", "mean_observed_peak"]]
                    st.bar_chart(chart_df)

            st.markdown("**Diagnostics**")
            st.json(diagnostics)
        except Exception as exc:
            st.error(f"Fit failed: {exc}")


def main() -> None:
    st.set_page_config(page_title="PMDE Evaluation Dashboard", layout="wide")
    st.title("Personal Metabolic Decision Engine — Evaluation Dashboard")

    with st.sidebar:
        st.markdown("### API Connection")
        api_base = st.text_input("API Base URL", value=API_BASE_DEFAULT)
        st.markdown("### Notes")
        st.caption("Run FastAPI first, then use this dashboard to inspect forecast, compare, fit, and calibration outputs.")

    tab1, tab2, tab3 = st.tabs(["Forecast", "Scenario Compare", "Fit + Calibration"])
    with tab1:
        render_forecast_tab(api_base)
    with tab2:
        render_compare_tab(api_base)
    with tab3:
        render_fit_tab(api_base)


if __name__ == "__main__":
    main()
