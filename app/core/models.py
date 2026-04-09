"""Pydantic domain and API models for Personal Metabolic Decision Engine v1."""

from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator, model_validator

from app.core.constants import (
    DEFAULT_DT_MIN,
    DEFAULT_EXERCISE_TYPE,
    DEFAULT_GI_PROXY,
    DEFAULT_HORIZON_MIN,
)
from app.core.validation import (
    validate_baseline_glucose,
    validate_confidence,
    validate_glucose_range,
    validate_positive,
)


RiskLevel = Literal["low", "medium", "high"]


class CGMReading(BaseModel):
    """Single CGM reading."""

    ts: datetime
    glucose: float = Field(..., description="Blood glucose in mg/dL.")

    @field_validator("glucose")
    @classmethod
    def _validate_glucose(cls, value: float) -> float:
        return validate_glucose_range(value)


class MealEvent(BaseModel):
    """Meal event input."""

    event_id: str
    ts: datetime
    carbs_g: float = Field(..., ge=0)
    protein_g: float = Field(default=0.0, ge=0)
    fat_g: float = Field(default=0.0, ge=0)
    fiber_g: float = Field(default=0.0, ge=0)
    meal_type: Optional[str] = None
    gi_proxy: float = Field(default=DEFAULT_GI_PROXY, ge=0.0, le=1.0)
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)

    @field_validator("confidence")
    @classmethod
    def _validate_confidence(cls, value: float) -> float:
        return validate_confidence(value)


class ExerciseEvent(BaseModel):
    """Exercise event input."""

    event_id: str
    start_ts: datetime
    duration_min: int = Field(..., gt=0)
    intensity: float = Field(..., ge=0.0, le=1.0)
    exercise_type: str = Field(default=DEFAULT_EXERCISE_TYPE)
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)

    @field_validator("confidence")
    @classmethod
    def _validate_confidence(cls, value: float) -> float:
        return validate_confidence(value)


class UserParams(BaseModel):
    """User-specific fitted parameters."""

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

    @field_validator("g_base")
    @classmethod
    def _validate_g_base(cls, value: float) -> float:
        return validate_baseline_glucose(value)

    @field_validator(
        "k_ins",
        "abs_a",
        "abs_b",
    )
    @classmethod
    def _validate_positive_fields(cls, value: float) -> float:
        return validate_positive("parameter", value, allow_zero=False)

    @field_validator(
        "k_ex",
        "hepatic_base",
        "k_fat_delay",
        "k_fiber_blunt",
        "k_protein_smooth",
    )
    @classmethod
    def _validate_non_negative_fields(cls, value: float) -> float:
        return validate_positive("parameter", value, allow_zero=True)

    @field_validator("w1", "w2")
    @classmethod
    def _validate_weight(cls, value: float) -> float:
        if not (0.0 <= value <= 1.0):
            raise ValueError("weights must be between 0 and 1")
        return value

    @model_validator(mode="after")
    def _validate_relationships(self) -> "UserParams":
        if not self.abs_a > self.abs_b:
            raise ValueError("abs_a must be greater than abs_b")
        if abs((self.w1 + self.w2) - 1.0) > 1e-6:
            raise ValueError("w1 + w2 must equal 1.0")
        return self


class ForecastPoint(BaseModel):
    """Single forecast point."""

    t_min: int = Field(..., ge=0)
    glucose: float

    @field_validator("glucose")
    @classmethod
    def _validate_glucose(cls, value: float) -> float:
        return validate_glucose_range(value)


class ForecastSummary(BaseModel):
    """Summary metrics for a forecast."""

    peak_glucose: float
    peak_time_min: int = Field(..., ge=0)
    nadir_glucose: float
    nadir_time_min: int = Field(..., ge=0)
    auc_above_baseline: float = Field(..., ge=0.0)
    time_to_baseline_min: Optional[int] = Field(default=None, ge=0)
    dip_risk: RiskLevel
    prolonged_elevation_risk: RiskLevel

    @field_validator("peak_glucose", "nadir_glucose")
    @classmethod
    def _validate_glucose_fields(cls, value: float) -> float:
        return validate_glucose_range(value)


class Recommendation(BaseModel):
    """Recommendation output."""

    best_action: str
    estimated_peak_reduction: float = Field(..., ge=0.0)
    estimated_auc_reduction_pct: float = Field(..., ge=0.0)
    confidence: float = Field(..., ge=0.0, le=1.0)

    @field_validator("confidence")
    @classmethod
    def _validate_confidence(cls, value: float) -> float:
        return validate_confidence(value)


class ForecastRequest(BaseModel):
    """Forecast API request."""

    user_id: str
    current_glucose: float
    current_time: datetime
    meals: list[MealEvent] = Field(default_factory=list)
    exercises: list[ExerciseEvent] = Field(default_factory=list)
    params: UserParams
    horizon_min: int = Field(default=DEFAULT_HORIZON_MIN, gt=0)
    dt_min: int = Field(default=DEFAULT_DT_MIN, gt=0)

    @field_validator("current_glucose")
    @classmethod
    def _validate_current_glucose(cls, value: float) -> float:
        return validate_glucose_range(value)


class ForecastBand(BaseModel):
    """Prediction band point for a single time step."""

    t_min: int = Field(..., ge=0)
    lower_glucose: float
    upper_glucose: float


class ForecastResponse(BaseModel):
    """Forecast API response."""

    forecast: list[ForecastPoint]
    forecast_bands: list[ForecastBand] = Field(default_factory=list)
    summary: ForecastSummary
    recommendation: Recommendation
    archetypes: list[str] = Field(default_factory=list)
    model_confidence: float = Field(..., ge=0.0, le=1.0)
    diagnostics: dict = Field(default_factory=dict)

    @field_validator("model_confidence")
    @classmethod
    def _validate_confidence(cls, value: float) -> float:
        return validate_confidence(value)


class FitParamsRequest(BaseModel):
    """Parameter fitting request."""

    user_id: str
    cgm_readings: list[CGMReading]
    meal_events: list[MealEvent] = Field(default_factory=list)
    exercise_events: list[ExerciseEvent] = Field(default_factory=list)


class FitReport(BaseModel):
    """Fit quality report."""

    rmse: float = Field(..., ge=0.0)
    peak_error_median: float = Field(..., ge=0.0)
    peak_time_error_median_min: int = Field(..., ge=0)
    segments_used: int = Field(..., ge=0)
    constraints_satisfied: bool


class FitParamsResponse(BaseModel):
    """Parameter fitting response."""

    params: UserParams
    fit_report: FitReport
    diagnostics: dict = Field(default_factory=dict)


class MealAdjustment(BaseModel):
    """Scenario meal adjustment."""

    time_shift_min: int = 0
    carb_scale: float = Field(default=1.0, gt=0.0)
    preload_protein_fiber: bool = False


class ExerciseAdjustment(BaseModel):
    """Scenario exercise adjustment."""

    add_walk_duration_min: int = Field(default=0, ge=0)
    start_offset_min: int = 0
    intensity: float = Field(default=0.5, ge=0.0, le=1.0)


class ScenarioInput(BaseModel):
    """Counterfactual scenario input."""

    scenario_id: str
    meal_adjustment: Optional[MealAdjustment] = None
    exercise_adjustment: Optional[ExerciseAdjustment] = None


class RankedScenario(BaseModel):
    """Ranked scenario output."""

    scenario_id: str
    score: float
    peak_glucose: float
    auc_above_baseline: float
    dip_risk: RiskLevel

    @field_validator("peak_glucose")
    @classmethod
    def _validate_peak_glucose(cls, value: float) -> float:
        return validate_glucose_range(value)


class ScenarioCompareRequest(BaseModel):
    """Scenario comparison request."""

    user_id: str
    current_glucose: float
    current_time: datetime
    base_meals: list[MealEvent] = Field(default_factory=list)
    base_exercises: list[ExerciseEvent] = Field(default_factory=list)
    params: UserParams
    scenarios: list[ScenarioInput] = Field(default_factory=list)

    @field_validator("current_glucose")
    @classmethod
    def _validate_current_glucose(cls, value: float) -> float:
        return validate_glucose_range(value)


class ScenarioCompareResponse(BaseModel):
    """Scenario comparison response."""

    ranked_scenarios: list[RankedScenario]
    best_scenario_id: str


class ScenarioCompareWithRecommendationResponse(BaseModel):
    """Scenario comparison response with top recommendation."""

    ranked_scenarios: list[RankedScenario]
    best_scenario_id: str
    recommendation: Recommendation
