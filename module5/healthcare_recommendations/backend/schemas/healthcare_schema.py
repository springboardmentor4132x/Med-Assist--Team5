"""
Module 5 - Member 1: Healthcare Recommendations schemas.
"""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field, field_validator


class HealthcareRecommendationRequest(BaseModel):
    """Input data for healthcare recommendation generation."""

    assessment_id: Optional[int] = Field(default=None, ge=1)
    predicted_disease: Optional[str] = Field(default=None, max_length=150)
    prediction_outcome: Optional[str] = Field(default=None, max_length=50)
    confidence_tier: Optional[str] = Field(default=None, max_length=100)

    symptoms: Optional[List[str]] = None
    duration_days: Optional[int] = Field(default=None, ge=1, le=365)

    emergency_detected: Optional[bool] = False
    emergency_level: Optional[str] = Field(default=None, max_length=30)
    matched_emergency_symptoms: Optional[List[str]] = None

    @field_validator("symptoms", "matched_emergency_symptoms")
    @classmethod
    def validate_symptom_lists(cls, value):
        if value is None:
            return None

        cleaned = []
        for index, item in enumerate(value, start=1):
            if not isinstance(item, str) or not item.strip():
                raise ValueError(
                    f"Symptom at position {index} must be a non-empty string."
                )
            cleaned.append(item.strip().lower())

        return cleaned


class HealthcareRecommendationItem(BaseModel):
    """One healthcare guidance recommendation."""

    condition_name: str
    title: str
    recommendation_text: str
    relevance_reason: str
    source: str
    source_url: Optional[str] = None


class HealthcareRecommendationResponse(BaseModel):
    """Structured healthcare recommendation output."""

    assessment_id: Optional[int] = None
    status: str
    identified_condition: Optional[str] = None
    prediction_uncertain: bool = False
    uncertainty_notice: Optional[str] = None

    emergency_priority: bool = False
    emergency_warning: Optional[str] = None
    matched_emergency_symptoms: List[str] = Field(default_factory=list)

    recommendations: List[HealthcareRecommendationItem] = Field(
        default_factory=list
    )

    message: str
    medical_disclaimer: str
    generated_at: datetime
