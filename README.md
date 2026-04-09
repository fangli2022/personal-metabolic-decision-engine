# Personal Metabolic Decision Engine v1

An interpretable, simulation-based glucose forecasting and recommendation engine.

## Purpose
This project predicts short-horizon glucose response using:
- CGM data
- meal events
- exercise events
- user-specific fitted parameters

It supports:
- 2-hour glucose forecasting
- scenario simulation
- recommendation ranking
- parameter fitting
- archetype labeling
- uncertainty/confidence scoring
- richer diagnostics reports
- forecast uncertainty bands
- replay-based backtesting and calibration reporting
- Streamlit / HTML evaluation dashboard

## Design Principles
- explicit physiological-style simulation
- deterministic output
- bounded parameters
- simulation-based recommendations
- production-oriented API design

## v1 Scope
Included:
- CGM preprocessing
- meal + exercise forecasting
- recommendation ranking
- optimizer-based parameter fitting
- confidence scoring
- diagnostics reporting
- forecast upper/lower prediction envelopes
- replay backtesting
- calibration report
- evaluation dashboard
- FastAPI endpoints

Excluded:
- medication modeling
- insulin dosing
- diagnosis
- advanced Bayesian state estimation
- reinforcement learning

## Core Formula
For each simulation step:

G_next = G_current + dt_min * (
    meal_rate
    - clear_rate
    - exercise_rate
    + hepatic_rate
)

Internal units:
- glucose: mg/dL
- time: minutes
- rates: mg/dL per minute

## API
- `POST /v1/forecast`
- `POST /v1/fit-params`
- `POST /v1/scenario-compare`
- `POST /v1/scenario-compare-with-recommendation`

## Local Setup (Windows)
```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Run Tests
```bash
.venv\Scripts\python -m pytest tests/ -v
```

## Run FastAPI Server
```bash
.venv\Scripts\uvicorn app.api.main:app --reload
# Endpoints at http://127.0.0.1:8000
```

## Run Streamlit Dashboard
```bash
# Start API first, then:
.venv\Scripts\streamlit run app/dashboard/streamlit_app.py
```

## Build HTML Report
```bash
.venv\Scripts\python -c "
from app.dashboard.report_builder import build_html_report
build_html_report(
    template_path='app/dashboard/report_template.html',
    output_path='pmde_report.html',
    forecast_response={},
    fit_response={}
)"
```

## Module Map
### Engine
- `app/engine/simulator.py` — discrete-time simulation loop
- `app/engine/meal.py` — two-phase absorption kernel
- `app/engine/clearance.py` — insulin-like clearance
- `app/engine/exercise.py` — exercise ramp/tail model
- `app/engine/hepatic.py` — hepatic glucose production
- `app/engine/metrics.py` — peak, nadir, AUC, dip risk
- `app/engine/recommendation.py` — simulation-based recommendation
- `app/engine/archetypes.py` — user archetype labeling
- `app/engine/confidence.py` — composite confidence score
- `app/engine/diagnostics.py` — diagnostic metadata builders

### Fitting
- `app/fitting/segment_builder.py` — event-centred historical segments
- `app/fitting/objective.py` — MSE + peak + regularisation loss
- `app/fitting/optimizer.py` — scipy L-BFGS-B bounded optimization
- `app/fitting/priors.py` — parameter defaults and bounds

### Preprocessing
- `app/preprocessing/pipeline.py` — full preprocessing pipeline
- `app/preprocessing/cgm_filter.py` — moving-average smoother
- `app/preprocessing/interpolation.py` — gap interpolation
- `app/preprocessing/outliers.py` — rate-of-change outlier detection

### Backtesting / Calibration
- `app/backtesting/harness.py` — replay-based backtesting
- `app/backtesting/calibration.py` — calibration report builder

### Dashboard
- `app/dashboard/streamlit_app.py` — evaluation dashboard
- `app/dashboard/report_builder.py` — HTML report generator
- `app/dashboard/report_template.html` — report template

## Status
All 11 tests pass. API fully functional. Dashboard runnable.
