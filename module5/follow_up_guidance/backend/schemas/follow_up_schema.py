"""Pydantic schemas for Module 5 Member 4 - Follow-up Guidance."""

from datetime import datetime, timezone
from typing import List, Optional

from pydantic import BaseModel, Field, field_validator


class FollowUpGuidanceRequest(BaseModel):
    """Validated input for generating follow-up guidance."""

    assessment_id: Optional[int] = None
    predicted_disease: Optional[str] = None
    prediction_outcome: Optional[str] = None
    confidence_tier: Optional[str] = None
    severity_level: Optional[str] = None
    duration_days: Optional[int] = Field(default=None, ge=1)
    symptoms: List[str] = Field(default_factory=list)
    emergency_detected: bool = False
    emergency_level: Optional[str] = None

    @field_validator("symptoms")
    @classmethod
    def validate_symptoms(cls, symptoms):
        cleaned = []

        for symptom in symptoms:
            if not isinstance(symptom, str) or not symptom.strip():
                raise ValueError("Symptoms must contain non-empty strings.")

            normalized = symptom.strip().lower()

            if normalized not in cleaned:
                cleaned.append(normalized)

        return cleaned


class FollowUpGuidanceItem(BaseModel):
    """A single follow-up suggestion."""

    category: str
    recommendation: str
    timeframe: str
    reason: Optional[str] = None


class FollowUpGuidanceResponse(BaseModel):
    """Structured follow-up guidance response."""

    assessment_id: Optional[int] = None
    identified_condition: Optional[str] = None
    status: str
    prediction_uncertain: bool = False
    follow_up_required: bool = True
    follow_up_timeframe: str
    recommendations: List[FollowUpGuidanceItem] = Field(default_factory=list)
    emergency_priority: bool = False
    emergency_warning: Optional[str] = None
    disclaimer: str
    generated_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
