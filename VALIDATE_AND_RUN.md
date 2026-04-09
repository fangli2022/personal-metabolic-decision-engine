# VALIDATE_AND_RUN.md

Please validate, fix, and run this project end to end.

Project:
Personal Metabolic Decision Engine v1

Primary goals:
1. install dependencies
2. validate project structure and imports
3. run the full test suite
4. fix all code issues until tests pass
5. run the FastAPI server locally
6. validate all API endpoints
7. run the Streamlit dashboard
8. validate the HTML report builder
9. document exactly what was fixed and how to run everything

Execution rules:
- Do not rewrite the architecture unless necessary.
- Preserve the existing simulation-first, interpretable design.
- Prefer minimal, targeted fixes.
- Keep all units in mg/dL and minutes.
- Do not remove features just to make tests pass.
- If a module is missing or inconsistent, implement the smallest correct fix.
- If there are version conflicts, resolve them cleanly and update requirements if needed.
- If tests fail, fix root causes, not symptoms.
- After each major step, update progress in a concise way.

Please do this in the following order.

## Step 1 — Inspect repo
- Read:
  - README.md
  - CLAUDE.md
  - PLAN.md
  - TASKS.md
  - CONTRACTS.md
- Summarize:
  - current modules
  - likely breakpoints
  - missing files or mismatches

## Step 2 — Environment setup
- Create and activate a local virtual environment
- Install dependencies from requirements.txt
- If installation fails, fix dependency issues
- Show the exact commands used

## Step 3 — Static validation
- Check for:
  - broken imports
  - mismatched model fields
  - missing __init__.py or missing modules
  - outdated references after recent additions
  - test/data contract mismatches
- Fix all import and schema inconsistencies

## Step 4 — Run tests
- Run pytest
- Categorize failures by:
  - model/schema failures
  - engine logic failures
  - API failures
  - dashboard/report failures
- Fix all failing tests
- Re-run until green

## Step 5 — Validate FastAPI app
- Start the API:
  - uvicorn app.api.main:app --reload
- Validate these endpoints:
  - GET /health
  - POST /v1/forecast
  - POST /v1/fit-params
  - POST /v1/scenario-compare
  - POST /v1/scenario-compare-with-recommendation
- Use realistic sample payloads
- Confirm response shape matches models
- Fix any runtime errors

## Step 6 — Validate forecast behavior
- Run at least one realistic forecast request
- Confirm response includes:
  - forecast
  - forecast_bands
  - summary
  - recommendation
  - archetypes
  - model_confidence
  - diagnostics
- Check for obvious numerical issues:
  - NaN
  - negative times
  - invalid bands
  - unstable trajectories

## Step 7 — Validate fit behavior
- Run fit-params on sample historical CGM + meal/exercise data
- Confirm response includes:
  - params
  - fit_report
  - diagnostics
  - backtesting
  - calibration_report
- Validate:
  - abs_a > abs_b
  - w1 + w2 == 1
  - g_base in allowed range
  - constraints_satisfied is true

## Step 8 — Validate Streamlit dashboard
- Run:
  - streamlit run app/dashboard/streamlit_app.py
- Confirm:
  - app loads
  - Forecast tab works
  - Scenario Compare tab works
  - Fit + Calibration tab works
- Fix broken imports, JSON parsing, dataframe/chart issues, or endpoint assumptions

## Step 9 — Validate HTML report builder
- Run the HTML report builder using sample forecast_response and fit_response
- Confirm the output HTML file is created and contains populated values
- Fix any templating or serialization issues

## Step 10 — Clean up and harden
- Remove any dead code that causes confusion
- Add missing guardrails for empty inputs where necessary
- Keep changes minimal but production-shaped
- Update requirements.txt only if needed
- Update README.md with exact working commands

## Step 11 — Final deliverables
At the end, provide:
1. a summary of all issues found
2. a summary of all fixes made
3. exact commands to run:
   - tests
   - FastAPI
   - Streamlit
   - HTML report generation
4. any remaining known limitations
5. whether the project is now:
   - test-clean
   - API-runnable
   - dashboard-runnable

Important:
- Actually execute commands, do not just describe them.
- If you hit a blocker, diagnose it and fix it.
- Keep going until the repo is runnable.