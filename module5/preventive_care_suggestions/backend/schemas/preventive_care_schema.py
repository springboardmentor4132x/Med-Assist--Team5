"""
Pydantic v2 schemas for Module 5 – Component 2: Preventive Care Suggestions.
"""

from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field, field_validator


class PreventiveCareGenerateRequest(BaseModel):
    """
    Input contract for generating Preventive Care Suggestions using available
    PatientSymptom, Module 3 prediction, and Module 4 emergency assessment fields.
    """

    assessment_id: Optional[int] = Field(
        default=None,
        ge=1,
        description="Optional ID of the user's stored PatientSymptom assessment record.",
    )
    predicted_disease: Optional[str] = Field(default=None, max_length=150)
    prediction_outcome: Optional[str] = Field(default=None, max_length=50)
    confidence_tier: Optional[str] = Field(default=None, max_length=100)
    category: Optional[str] = Field(default=None, max_length=150)
    top_predictions: Optional[List[Dict[str, Any]]] = None

    symptoms: Optional[List[str]] = None
    age: Optional[int] = Field(default=None, ge=0, le=125)
    gender: Optional[str] = Field(default=None, max_length=30)
    blood_pressure: Optional[str] = Field(default=None, max_length=30)
    cholesterol_level: Optional[str] = Field(default=None, max_length=30)
    duration_days: Optional[int] = Field(default=None, ge=1, le=365)

    # Module 4 Emergency Case Identification fields
    emergency_detected: Optional[bool] = None
    emergency_level: Optional[str] = Field(default=None, max_length=30)
    matched_emergency_symptoms: Optional[List[str]] = None

    @field_validator("symptoms")
    @classmethod
    def validate_symptoms(cls, value: Optional[List[str]]) -> Optional[List[str]]:
        if value is None:
            return None
        cleaned: List[str] = []
        for idx, item in enumerate(value, start=1):
            if not isinstance(item, str) or not item.strip():
                raise ValueError(f"Symptom at position {idx} must be a non-empty string.")
            cleaned.append(item.strip().lower())
        return cleaned

    @field_validator("blood_pressure", "cholesterol_level")
    @classmethod
    def validate_vital_tier(cls, value: Optional[str]) -> Optional[str]:
        if value is None or not value.strip():
            return None
        normalized = value.strip().capitalize()
        if normalized not in {"Low", "Normal", "High"}:
            raise ValueError("Value must be Low, Normal, or High.")
        return normalized


class PreventiveCareSuggestionItem(BaseModel):
    """Single preventive care suggestion retrieved from RecommendationKnowledgeBase."""

    recommendation_id: int
    condition_name: str
    recommendation_type: str
    recommendation_text: str
    relevance_reason: str
    source: str

    model_config = ConfigDict(from_attributes=True)


class PreventiveCareResponse(BaseModel):
    """Structured response returned for Preventive Care Suggestions."""

    record_id: Optional[int] = None
    assessment_id: Optional[int] = None
    status: str
    identified_concerns: List[str] = Field(default_factory=list)
    unmapped_conditions: List[str] = Field(default_factory=list)
    prediction_uncertain: bool = False
    uncertainty_notice: Optional[str] = None
    emergency_priority: bool = False
    emergency_warning: Optional[str] = None
    matched_emergency_symptoms: List[str] = Field(default_factory=list)
    suggestions: List[PreventiveCareSuggestionItem] = Field(default_factory=list)
    message: str
    medical_disclaimer: str
    generated_at: datetime


class KnowledgeBaseEntryResponse(BaseModel):
    """Knowledge base record exposed for inspection/verification."""

    recommendation_id: int
    condition_name: str
    recommendation_type: str
    recommendation_text: str
    relevance_reason: str
    source: str
    is_active: bool

    model_config = ConfigDict(from_attributes=True)


class KnowledgeBaseListResponse(BaseModel):
    """Response for GET /api/preventive-care/knowledge-base."""

    total_active_rules: int
    recommendation_type: str
    entries: List[KnowledgeBaseEntryResponse]
