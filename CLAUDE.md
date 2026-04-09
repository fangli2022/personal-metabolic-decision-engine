# CLAUDE.md

## Project
Personal Metabolic Decision Engine v1

## Mission
Build a production-oriented, explainable glucose forecasting and decision engine that uses:
- CGM time series
- meal events
- exercise events
- user-specific fitted parameters

The system must support:
1. short-horizon glucose forecasting (default 120 min)
2. scenario simulation ("what-if")
3. recommendation ranking
4. user parameter fitting from historical data
5. archetype labeling
6. JSON API exposure via FastAPI

This is NOT a generic ML black box.
This is an explicit, interpretable simulation engine with bounded parameters and deterministic behavior.

---

## Core Product Principle
The engine should not merely explain what happened.
It must forecast what will happen next and recommend the best next action.

Examples:
- predict peak glucose after a meal
- predict effect of post-meal walk
- compare meal timing alternatives
- detect late dip risk after meal + exercise

---

## Non-Goals for v1
Do NOT implement:
- insulin dosing logic
- medication modeling
- clinician-facing diagnosis
- deep Bayesian modeling
- reinforcement learning
- meal image recognition
- stress/sleep full causal modeling

---

## Engineering Principles
1. Prefer explicit simulation over black-box modeling.
2. Prefer small clean modules over large monoliths.
3. Keep units consistent internally: mg/dL and minutes.
4. Every parameter must be bounded and documented.
5. The code must be easy to test with deterministic fixtures.
6. All APIs must use typed Pydantic models.
7. The simulator must be stable under noisy CGM and missing events.
8. Recommendation generation must be simulation-based, not LLM-based.
9. Separate online inference from offline parameter fitting.
10. Build for future extension, but keep v1 simple.

---

## Required Repo Structure
Implement the repo roughly like this:

.
├─ app/
│  ├─ api/
│  │  ├─ main.py
│  │  ├─ routes_forecast.py
│  │  ├─ routes_fit.py
│  │  └─ routes_compare.py
│  ├─ core/
│  │  ├─ models.py
│  │  ├─ constants.py
│  │  ├─ validation.py
│  │  └─ units.py
│  ├─ engine/
│  │  ├─ simulator.py
│  │  ├─ meal.py
│  │  ├─ exercise.py
│  │  ├─ clearance.py
│  │  ├─ hepatic.py
│  │  ├─ metrics.py
│  │  ├─ recommendation.py
│  │  ├─ archetypes.py
│  │  └─ confidence.py
│  ├─ fitting/
│  │  ├─ segment_builder.py
│  │  ├─ objective.py
│  │  ├─ optimizer.py
│  │  └─ priors.py
│  ├─ preprocessing/
│  │  ├─ cgm_filter.py
│  │  ├─ interpolation.py
│  │  └─ outliers.py
│  └─ services/
│     ├─ forecast_service.py
│     ├─ fit_service.py
│     └─ compare_service.py
├─ tests/
│  ├─ test_simulator.py
│  ├─ test_meal_kernel.py
│  ├─ test_exercise.py
│  ├─ test_metrics.py
│  ├─ test_recommendation.py
│  ├─ test_api_forecast.py
│  └─ fixtures/
├─ docs/
│  ├─ algorithm_spec.md
│  ├─ contracts.md
│  └─ examples.md
├─ requirements.txt
└─ README.md

---

## Implementation Order
Implement in this exact order unless blocked:

### Phase 1 — Core Domain Models
- create typed dataclasses / Pydantic models for:
  - CGMReading
  - MealEvent
  - ExerciseEvent
  - UserParams
  - ForecastPoint
  - ForecastSummary
  - Recommendation
- add validation and bounds

### Phase 2 — Simulation Engine
- implement meal kernel
- implement clearance term
- implement exercise term
- implement hepatic term
- implement simulator loop
- ensure deterministic output

### Phase 3 — Forecast Metrics
- peak glucose
- peak time
- nadir glucose
- nadir time
- AUC above baseline
- time to baseline
- dip risk
- prolonged elevation risk

### Phase 4 — Scenario Comparison
- compare multiple candidate actions
- rank by objective
- return best action and deltas

### Phase 5 — Recommendation Layer
- finite candidate action generation
- run scenario simulations
- score each scenario
- return top action

### Phase 6 — Parameter Fitting
- build historical segments
- define loss function
- bounded optimization
- fit user params
- emit fit quality report

### Phase 7 — FastAPI Exposure
- POST /v1/forecast
- POST /v1/fit-params
- POST /v1/scenario-compare

### Phase 8 — Tests + Docs
- unit tests
- API tests
- example payloads
- README

---

## Modeling Rules

### Core State Equation
Use discrete-time simulation:

G_next = G_current + dt * (
    meal_rate
    - clear_rate
    - exercise_rate
    + hepatic_rate
)

Use:
- G in mg/dL
- dt in minutes
- all rates in mg/dL per minute

### Meal Model
Use a two-phase absorption kernel:

K_meal(tau) =
    w1_eff * tau * exp(-a_eff * tau)
  + w2_eff * tau * exp(-b_eff * tau)

where:
- tau >= 0
- abs_a > abs_b > 0
- w2_eff = 1 - w1_eff

Meal macros should affect timing/shape more than total area.
Prefer changing:
- a_eff
- b_eff
- w1_eff

rather than aggressively shrinking total meal impact.

### Clearance Model
Use:
clear_rate = k_ins * max(0, G - g_base)

### Exercise Model
Use:
exercise_rate = k_ex * intensity * shape(t)

Default shape:
- ramp up during first 10 min
- flat during active exercise
- optional exponential decay tail for 30 min after

### Hepatic Model
For v1:
hepatic_rate = hepatic_base

---

## Parameter Bounds
Enforce:
- g_base in [70, 110]
- k_ins > 0
- k_ex >= 0
- hepatic_base >= 0
- abs_a > abs_b > 0
- w1 in [0, 1]
- w2 = 1 - w1

The engine must never accept invalid user parameters.

---

## Recommendation Logic
Recommendations must be generated from scenario simulation, not hand-wavy heuristics.

Candidate actions should include:
- eat now
- eat later
- reduce carbs by 25%
- preload vegetables/protein
- add walk 10/15/20 min
- shift exercise earlier/later
- lower exercise intensity

Score scenarios using:
- lower peak preferred
- lower AUC preferred
- lower dip risk preferred
- practical feasibility preferred

---

## Output Requirements
Every forecast response must include:
1. forecast trajectory
2. summary metrics
3. recommendation
4. model confidence

Every fit response must include:
1. fitted params
2. fit metrics
3. constraints status

Every compare response must include:
1. ranked scenarios
2. peak deltas
3. AUC deltas
4. dip-risk deltas

---

## Testing Requirements
At minimum add tests for:
- meal kernel shape validity
- exercise ramp/tail validity
- simulator monotonicity sanity checks
- peak timing extraction
- AUC calculation
- recommendation ranking
- API schema validation

Use small deterministic fixtures.
Do not rely on external APIs.
Do not skip tests.

---

## Coding Style
- Python 3.11+
- type hints everywhere
- docstrings for public functions
- no notebook-only logic inside core engine
- no giant god-classes
- prefer pure functions for model terms
- keep side effects at service/API layer only

---

## When stuck
If implementation details are ambiguous:
1. keep physiology simple
2. preserve interpretability
3. preserve numerical stability
4. choose the smaller v1 solution
5. leave clear TODO notes for v1.1
