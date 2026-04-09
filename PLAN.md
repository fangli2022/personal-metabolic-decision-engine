# PLAN.md

## Goal
Implement a minimal but production-shaped Personal Metabolic Decision Engine v1.

---

## Milestone 1 — Domain Models and Validation
### Deliverables
- app/core/models.py
- app/core/validation.py
- app/core/constants.py

### Tasks
- define Pydantic request/response schemas
- define internal dataclasses if useful
- add validation for parameter bounds
- normalize units to minutes and mg/dL

### Acceptance Criteria
- invalid params rejected
- schemas serialize and deserialize correctly
- unit tests pass

---

## Milestone 2 — Core Simulation Engine
### Deliverables
- app/engine/meal.py
- app/engine/clearance.py
- app/engine/exercise.py
- app/engine/hepatic.py
- app/engine/simulator.py

### Tasks
- implement 2-phase meal kernel
- implement effective parameter adjustment from macros
- implement clearance term
- implement exercise ramp + steady + tail
- implement discrete-time simulation loop

### Acceptance Criteria
- simulator runs from fixture input
- no NaNs or unstable values
- glucose clipped to plausible range
- deterministic for same inputs

---

## Milestone 3 — Forecast Metrics
### Deliverables
- app/engine/metrics.py

### Tasks
- implement:
  - peak glucose
  - peak time
  - nadir glucose
  - nadir time
  - AUC above baseline
  - time to baseline
  - dip risk
  - prolonged elevation risk

### Acceptance Criteria
- metrics match fixture expectations
- tests cover edge cases

---

## Milestone 4 — Recommendation and Scenario Comparison
### Deliverables
- app/engine/recommendation.py
- app/services/compare_service.py

### Tasks
- generate finite scenario candidates
- simulate each scenario
- compute objective score
- rank scenarios
- select best recommendation

### Acceptance Criteria
- compare endpoint can rank 3+ scenarios
- recommendation includes confidence and expected deltas

---

## Milestone 5 — Preprocessing
### Deliverables
- app/preprocessing/cgm_filter.py
- app/preprocessing/interpolation.py
- app/preprocessing/outliers.py

### Tasks
- smooth CGM lightly
- interpolate short gaps
- flag larger gaps
- detect obvious outliers

### Acceptance Criteria
- preprocessing preserves peaks
- invalid segments can be excluded from fitting

---

## Milestone 6 — Parameter Fitting
### Deliverables
- app/fitting/segment_builder.py
- app/fitting/objective.py
- app/fitting/optimizer.py
- app/fitting/priors.py

### Tasks
- construct event-centered historical segments
- implement weighted loss:
  - MSE
  - peak error
  - nadir error
  - time-to-baseline error
  - regularization
- optimize bounded parameters with scipy

### Acceptance Criteria
- returns fitted params and fit quality
- respects all constraints
- can fit synthetic fixture data

---

## Milestone 7 — API
### Deliverables
- app/api/main.py
- app/api/routes_forecast.py
- app/api/routes_fit.py
- app/api/routes_compare.py

### Endpoints
- POST /v1/forecast
- POST /v1/fit-params
- POST /v1/scenario-compare

### Acceptance Criteria
- endpoints return valid JSON
- examples documented
- API tests pass

---

## Milestone 8 — Archetypes and Confidence
### Deliverables
- app/engine/archetypes.py
- app/engine/confidence.py

### Tasks
- map params + forecast behavior to labels
- produce confidence score from:
  - event confidence
  - fit quality
  - data quality

### Acceptance Criteria
- labels are deterministic
- confidence in [0,1]

---

## Milestone 9 — Docs and Examples
### Deliverables
- README.md
- docs/algorithm_spec.md
- docs/contracts.md
- docs/examples.md

### Acceptance Criteria
- repo is understandable to new engineer
- example requests can be run directly
