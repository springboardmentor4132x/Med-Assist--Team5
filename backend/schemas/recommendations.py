"""
MedAssist AI - Module 5: Pydantic Request & Response Schemas.

Defines a stable, documented contract for Module 5 Treatment Recommendation APIs
and future Module 6 Health Reports integration.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator


class RecommendationGenerateRequest(BaseModel):
    """
    Request payload for POST /recommendations/generate.

    Supports either:
    1. Assessment-ID driven generation (`assessment_id` / `patient_symptom_id`,
       optionally with `risk_assessment_id`), where Module 3 & 4 data are loaded
       from the database and existing services.
    2. Bundle generation (`patient`, `prediction`, `risk_assessment`) used by
       the live submission pipeline.

    User identity is always taken from the authenticated JWT session.
    """

    model_config = ConfigDict(extra="ignore")

    assessment_id: Optional[int] = Field(default=None, ge=1)
    patient_symptom_id: Optional[int] = Field(default=None, ge=1)
    risk_assessment_id: Optional[int] = Field(default=None, ge=1)

    patient: Optional[Dict[str, Any]] = None
    prediction: Optional[Dict[str, Any]] = None
    risk_assessment: Optional[Dict[str, Any]] = None

    @model_validator(mode="after")
    def validate_minimum_input(self) -> "RecommendationGenerateRequest":
        has_id = any(
            v is not None
            for v in (self.assessment_id, self.patient_symptom_id, self.risk_assessment_id)
        )
        if not has_id and self.patient is None:
            raise ValueError(
                "Provide assessment_id (or patient_symptom_id) or a patient assessment payload."
            )
        return self


class RecommendationItemSchema(BaseModel):
    """Individual structured recommendation item with source attribution."""

    model_config = ConfigDict(extra="allow")

    recommendation_id: Optional[int] = None
    condition_name: Optional[str] = None
    recommendation_type: Optional[str] = None
    title: Optional[str] = None
    recommendation_text: str
    relevance_reason: Optional[str] = None
    source: Optional[str] = None
    source_url: Optional[str] = None
    timeframe: Optional[str] = None
    priority: Optional[str] = None
    is_active: Optional[bool] = True


class LifestyleRecommendationsSchema(BaseModel):
    """Structured lifestyle guidance grouped into four subsections."""

    diet: List[RecommendationItemSchema] = Field(default_factory=list)
    physical_activity: List[RecommendationItemSchema] = Field(default_factory=list)
    sleep: List[RecommendationItemSchema] = Field(default_factory=list)
    general_wellness: List[RecommendationItemSchema] = Field(default_factory=list)


class PredictionSummarySchema(BaseModel):
    """Module 3 disease prediction summary."""

    model_config = ConfigDict(extra="allow")

    condition: str
    canonical_condition: Optional[str] = None
    confidence: Optional[str] = None
    confidence_score: Optional[float] = None
    is_confirmed: bool = False
    is_uncertain: bool = False
    uncertainty_notice: Optional[str] = None
    top_predictions: List[Dict[str, Any]] = Field(default_factory=list)
    symptoms: List[str] = Field(default_factory=list)


class RiskAssessmentSummarySchema(BaseModel):
    """Module 4 risk & emergency assessment summary."""

    model_config = ConfigDict(extra="allow")

    risk_level: str
    risk_category: Optional[str] = None
    risk_score: Optional[float] = None
    severity_level: Optional[str] = None
    emergency_detected: bool = False
    emergency_level: Optional[str] = None
    matched_emergency_symptoms: List[str] = Field(default_factory=list)
    high_risk_warning: Optional[str] = None


class StructuredRecommendationContentSchema(BaseModel):
    """Four-category structured recommendations block."""

    healthcare: List[RecommendationItemSchema] = Field(default_factory=list)
    preventive_care: List[RecommendationItemSchema] = Field(default_factory=list)
    lifestyle: LifestyleRecommendationsSchema = Field(
        default_factory=LifestyleRecommendationsSchema
    )
    follow_up: List[RecommendationItemSchema] = Field(default_factory=list)


class FollowUpSummarySchema(BaseModel):
    """Summary of recommended follow-up action and urgency."""

    follow_up_required: bool = True
    timeframe: Optional[str] = None
    priority: str = "routine"


class RecommendationResponse(BaseModel):
    """
    Stable Module 5 API response contract (also consumed by Module 6).
    Includes backward-compatible sub-module fields for PatientResults & PDF reports.
    """

    model_config = ConfigDict(extra="allow")

    assessment_id: Optional[int] = None
    risk_assessment_id: Optional[int] = None
    generated_at: datetime
    prediction: PredictionSummarySchema
    risk_assessment: RiskAssessmentSummarySchema
    recommendations: StructuredRecommendationContentSchema
    follow_up_summary: Optional[FollowUpSummarySchema] = None
    medical_disclaimer: str

    # Backward-compatible blocks for existing PatientResults & Module 6 consumers
    message: str = "Module 5 recommendation generation completed"
    healthcare_recommendations: Optional[Dict[str, Any]] = None
    preventive_care: Optional[Dict[str, Any]] = None
    lifestyle_advice: Optional[Dict[str, Any]] = None
    follow_up_guidance: Optional[Dict[str, Any]] = None


class RecommendationHistoryItem(BaseModel):
    """Single historical treatment recommendation entry for an assessment."""

    session_id: int
    assessment_id: int
    risk_assessment_id: Optional[int] = None
    predicted_condition: Optional[str] = None
    prediction_confidence: Optional[str] = None
    is_confirmed: bool = False
    is_uncertain: bool = False
    risk_level: Optional[str] = None
    severity_level: Optional[str] = None
    emergency_detected: bool = False
    generated_at: datetime
    recommendation_count: int = 0
    response_payload: Optional[RecommendationResponse] = None


class RecommendationHistoryResponse(BaseModel):
    """List of past treatment recommendations for the authenticated user."""

    total: int
    history: List[RecommendationHistoryItem] = Field(default_factory=list)
