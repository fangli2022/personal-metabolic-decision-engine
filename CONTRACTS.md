# CONTRACTS.md

## Units
Internal units:
- glucose: mg/dL
- time: minutes
- rates: mg/dL per minute

All modules must preserve these units consistently.

---

## Core Formula

For each simulation step:

G_next = G_current + dt_min * (
    meal_rate
    - clear_rate
    - exercise_rate
    + hepatic_rate
)

---

## Data Models

### CGMReading
```python
class CGMReading(BaseModel):
    ts: datetime
    glucose: float
```

### MealEvent
```python
class MealEvent(BaseModel):
    event_id: str
    ts: datetime
    carbs_g: float
    protein_g: float = 0.0
    fat_g: float = 0.0
    fiber_g: float = 0.0
    meal_type: str | None = None
    gi_proxy: float = 0.5
    confidence: float = 1.0
```

### ExerciseEvent
```python
class ExerciseEvent(BaseModel):
    event_id: str
    start_ts: datetime
    duration_min: int
    intensity: float
    exercise_type: str = "walk"
    confidence: float = 1.0
```

### UserParams
```python
class UserParams(BaseModel):
    g_base: float
    k_ins: float
    k_ex: float
    hepatic_base: float
    abs_a: float
    abs_b: float
    w1: float
    w2: float
    k_fat_delay: float = 0.0
    k_fiber_blunt: float = 0.0
    k_protein_smooth: float = 0.0
```

---

## API Contracts

### POST /v1/forecast
#### Request
```json
{
  "user_id": "u123",
  "current_glucose": 104,
  "current_time": "2026-04-09T20:00:00",
  "meals": [],
  "exercises": [],
  "params": {
    "g_base": 95,
    "k_ins": 0.018,
    "k_ex": 0.70,
    "hepatic_base": 0.04,
    "abs_a": 0.055,
    "abs_b": 0.012,
    "w1": 0.72,
    "w2": 0.28
  },
  "horizon_min": 120,
  "dt_min": 5
}
```

#### Response
```json
{
  "forecast": [
    {"t_min": 0, "glucose": 104.0},
    {"t_min": 5, "glucose": 107.2}
  ],
  "summary": {
    "peak_glucose": 132.0,
    "peak_time_min": 35,
    "nadir_glucose": 92.0,
    "nadir_time_min": 105,
    "auc_above_baseline": 410.2,
    "time_to_baseline_min": 95,
    "dip_risk": "low",
    "prolonged_elevation_risk": "low"
  },
  "recommendation": {
    "best_action": "Walk 15 minutes within 20 minutes after meal",
    "estimated_peak_reduction": 14.0,
    "estimated_auc_reduction_pct": 18.0,
    "confidence": 0.81
  },
  "archetypes": [
    "fast_absorber",
    "exercise_sensitive",
    "good_clearance"
  ],
  "model_confidence": 0.77
}
```

---

### POST /v1/fit-params
#### Request
```json
{
  "user_id": "u123",
  "cgm_readings": [],
  "meal_events": [],
  "exercise_events": []
}
```

#### Response
```json
{
  "params": {
    "g_base": 95.2,
    "k_ins": 0.019,
    "k_ex": 0.68,
    "hepatic_base": 0.03,
    "abs_a": 0.051,
    "abs_b": 0.014,
    "w1": 0.69,
    "w2": 0.31
  },
  "fit_report": {
    "rmse": 9.4,
    "peak_error_median": 11.0,
    "peak_time_error_median_min": 14,
    "segments_used": 23,
    "constraints_satisfied": true
  }
}
```

---

### POST /v1/scenario-compare
#### Request
```json
{
  "user_id": "u123",
  "current_glucose": 104,
  "current_time": "2026-04-09T20:00:00",
  "base_meals": [],
  "base_exercises": [],
  "params": {},
  "scenarios": [
    {
      "scenario_id": "eat_now",
      "meal_adjustment": {"time_shift_min": 0},
      "exercise_adjustment": null
    },
    {
      "scenario_id": "eat_now_walk_15",
      "meal_adjustment": {"time_shift_min": 0},
      "exercise_adjustment": {
        "add_walk_duration_min": 15,
        "start_offset_min": 20,
        "intensity": 0.5
      }
    }
  ]
}
```

#### Response
```json
{
  "ranked_scenarios": [
    {
      "scenario_id": "eat_now_walk_15",
      "score": 0.84,
      "peak_glucose": 128.0,
      "auc_above_baseline": 350.0,
      "dip_risk": "low"
    },
    {
      "scenario_id": "eat_now",
      "score": 0.61,
      "peak_glucose": 142.0,
      "auc_above_baseline": 430.0,
      "dip_risk": "low"
    }
  ],
  "best_scenario_id": "eat_now_walk_15"
}
```

---

## Acceptance Criteria

### Simulator
- deterministic
- bounded
- no NaN/inf
- supports multiple overlapping meals
- supports multiple exercises
- plausible glucose outputs

### Metrics
- correct peak/nadir extraction
- AUC computed against baseline
- time-to-baseline robust to noisy tail

### Fitting
- respects parameter bounds
- can fit synthetic fixture data
- returns fit quality report

### API
- validates request schema
- handles errors gracefully
- returns typed JSON responses
