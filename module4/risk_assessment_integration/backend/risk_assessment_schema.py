from typing import List, Optional, Dict
from pydantic import BaseModel, Field


class RiskAssessmentRequest(BaseModel):
    patient_symptom_id: int = Field(
        ...,
        gt=0,
        description="ID of the saved patient symptom record",
    )


class RiskAssessmentResponse(BaseModel):
    assessment_id: int
    patient_symptom_id: int

    severity_level: str
    symptom_count: int
    duration_days: int

    risk_score: Optional[float] = None
    risk_category: Optional[str] = None

    risk_score_breakdown: Dict[str, int] = Field(default_factory=dict)
    category_explanation: Optional[str] = None

    emergency_detected: bool
    emergency_level: Optional[str] = None
    matched_symptoms: List[str] = Field(default_factory=list)
    emergency_message: Optional[str] = None

    assessment_notice: str
