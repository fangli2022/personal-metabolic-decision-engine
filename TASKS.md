# TASKS.md

## Priority Order
Always work top to bottom unless a dependency forces reordering.

---

## P0 — Repository Scaffold
- [ ] create project structure
- [ ] add requirements.txt
- [ ] add pyproject.toml if needed
- [ ] add test scaffold
- [ ] add README stub

---

## P1 — Core Models
- [ ] create CGMReading model
- [ ] create MealEvent model
- [ ] create ExerciseEvent model
- [ ] create UserParams model
- [ ] create ForecastPoint model
- [ ] create ForecastSummary model
- [ ] create Recommendation model
- [ ] create ForecastRequest / Response models
- [ ] create FitParamsRequest / Response models
- [ ] create ScenarioCompareRequest / Response models

---

## P2 — Validation
- [ ] validate glucose ranges
- [ ] validate parameter bounds
- [ ] validate abs_a > abs_b
- [ ] validate w1 + w2 consistency
- [ ] validate intensity in [0,1]
- [ ] validate timestamps ordering

---

## P3 — Meal Engine
- [ ] implement meal kernel base function
- [ ] implement effective parameter adjustment
- [ ] implement meal_rate for a single meal
- [ ] implement aggregation across active meals
- [ ] add tests for kernel behavior

Expected behavior:
- higher GI shifts earlier/faster peak
- more fat/fiber reduces early sharpness
- kernel never returns negative rate

---

## P4 — Clearance Engine
- [ ] implement clear_rate(g, params)
- [ ] add tests:
  - zero below baseline
  - positive above baseline
  - monotonic increase with glucose

---

## P5 — Exercise Engine
- [ ] implement exercise shape
- [ ] implement ramp-up
- [ ] implement steady state
- [ ] implement optional tail decay
- [ ] implement aggregate exercise_rate
- [ ] add tests

---

## P6 — Hepatic Engine
- [ ] implement constant hepatic rate
- [ ] add tests

---

## P7 — Simulator
- [ ] implement discrete-time simulation loop
- [ ] maintain internal minute-based units
- [ ] clip glucose to plausible range
- [ ] store forecast trajectory
- [ ] add deterministic fixture tests

---

## P8 — Metrics
- [ ] implement peak glucose
- [ ] implement peak time
- [ ] implement nadir glucose
- [ ] implement nadir time
- [ ] implement AUC above baseline
- [ ] implement time to baseline
- [ ] implement dip risk
- [ ] implement prolonged elevation risk

---

## P9 — Scenario Engine
- [ ] define scenario candidate model
- [ ] implement scenario generator
- [ ] implement scoring objective
- [ ] implement ranking
- [ ] add tests for ranking consistency

---

## P10 — Recommendation Engine
- [ ] select top scenario
- [ ] format best_action message
- [ ] compute expected reduction deltas
- [ ] attach confidence

---

## P11 — Preprocessing
- [ ] implement CGM smoothing
- [ ] implement gap interpolation
- [ ] implement outlier flagging
- [ ] add tests preserving peaks

---

## P12 — Segment Builder
- [ ] create meal-only segment extraction
- [ ] create meal+exercise segment extraction
- [ ] create fasting segment extraction
- [ ] exclude poor-quality segments

---

## P13 — Objective Function
- [ ] implement weighted loss
- [ ] MSE term
- [ ] peak error term
- [ ] nadir error term
- [ ] time-to-baseline term
- [ ] regularization term

---

## P14 — Optimizer
- [ ] implement bounded optimization
- [ ] set sensible initial priors
- [ ] return fit quality report
- [ ] add synthetic-data fit test

---

## P15 — Archetypes
- [ ] implement fast absorber rule
- [ ] implement strong clearer rule
- [ ] implement exercise sensitive rule
- [ ] implement mixed meal stable rule

---

## P16 — Confidence
- [ ] define data quality score
- [ ] define fit quality score
- [ ] define event confidence combination
- [ ] combine into final confidence [0,1]

---

## P17 — API
- [ ] implement /v1/forecast
- [ ] implement /v1/fit-params
- [ ] implement /v1/scenario-compare
- [ ] add request validation
- [ ] add error handling
- [ ] add API tests

---

## P18 — Docs
- [ ] update README
- [ ] add local run instructions
- [ ] add sample requests
- [ ] add sample responses
- [ ] document assumptions and limitations
