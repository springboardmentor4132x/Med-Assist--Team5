"""
Pydantic v2 schemas for Module 4: Emergency Case Identification.
"""

from datetime import datetime
from typing import Any, List, Optional
from pydantic import BaseModel, ConfigDict, Field, field_validator

from module4.emergency_case_identification.backend.services.emergency_identifier import (
    validate_and_normalize_symptoms,
)


class EmergencyIdentifyRequest(BaseModel):
    """Incoming symptom payload for emergency warning identification."""

    symptoms: Any = Field(
        ...,
        description="List of patient-reported symptom strings to screen for emergency warning indicators.",
    )
    patient_symptom_id: Optional[int] = Field(
        default=None,
        ge=1,
        description="Optional ID of an associated PatientSymptom record in the database.",
    )

    @field_validator("symptoms")
    @classmethod
    def validate_symptoms(cls, value: Any) -> List[str]:
        return validate_and_normalize_symptoms(value)


class MatchedEmergencyRule(BaseModel):
    """Metadata describing a specific documented emergency rule matched by input."""

    rule_id: str
    warning_symptom: str
    category: str
    clinical_rationale: str
    matched_input: str


class EmergencyIdentifyResponse(BaseModel):
    """Response returned by POST /api/emergency/identify."""

    assessment_id: Optional[int] = None
    emergency_detected: bool
    emergency_level: str
    submitted_symptoms: List[str]
    matched_symptoms: List[str]
    matched_rules: List[MatchedEmergencyRule] = Field(default_factory=list)
    message: str
    safety_notice: str
    assessed_at: datetime


class EmergencyRuleDocument(BaseModel):
    """Documented rule schema suitable for healthcare professional review."""

    rule_id: str
    warning_symptom: str
    category: str
    clinical_rationale: str
    recognized_phrases: List[str]


class EmergencyRulesListResponse(BaseModel):
    """Response returned by GET /api/emergency/rules."""

    total_rules: int
    rules: List[EmergencyRuleDocument]
    clinical_review_note: str


class EmergencyAssessmentHistoryItem(BaseModel):
    """Stored emergency assessment history item for an authenticated user."""

    assessment_id: int
    user_id: Optional[int] = None
    patient_symptom_id: Optional[int] = None
    submitted_symptoms: List[str]
    emergency_detected: bool
    emergency_level: str
    matched_symptoms: List[str]
    message: str
    assessed_at: datetime

    model_config = ConfigDict(from_attributes=True)
