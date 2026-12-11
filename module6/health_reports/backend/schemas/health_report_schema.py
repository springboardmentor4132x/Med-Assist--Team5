"""
Pydantic v2 schemas for Module 6: Patient Health Summary & History / Health Reports.
"""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field, field_validator


def _ensure_utc(value: Optional[datetime]) -> Optional[datetime]:
    """Ensures naive UTC DB timestamps serialize with explicit UTC timezone info."""
    if value is not None and isinstance(value, datetime) and value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


class PatientProfileSummary(BaseModel):
    """Permitted patient profile fields displayed in summary and PDF reports."""

    user_id: int
    full_name: str
    email: str
    age: Optional[int] = None
    gender: Optional[str] = None
    blood_group: Optional[str] = None
    contact_number: Optional[str] = None
    emergency_contact: Optional[str] = None


class PredictionMatchItem(BaseModel):
    disease: str
    probability_percent: Optional[str] = None
    confidence_tier: Optional[str] = None
    category: Optional[str] = None
    clinical_reason: Optional[str] = None
    matched_symptoms: List[str] = Field(default_factory=list)


class DiseasePredictionSummary(BaseModel):
    """Adapter output representing Module 3 disease prediction results."""

    available: bool = False
    primary_prediction: str = "Not available"
    confidence_tier: str = "Not available"
    category: str = "Not available"
    top_predictions: List[PredictionMatchItem] = Field(default_factory=list)
    notice: Optional[str] = None


class RiskAssessmentSummary(BaseModel):
    """Adapter output representing Module 4 risk & emergency assessment results."""

    available: bool = False
    risk_assessment_id: Optional[int] = None
    severity_level: str = "Not available"
    risk_score: Optional[float] = None
    risk_category: str = "Not available"
    emergency_detected: Optional[bool] = None
    emergency_level: str = "Not available"
    matched_emergency_symptoms: List[str] = Field(default_factory=list)
    emergency_message: Optional[str] = None
    assessment_notice: Optional[str] = None


class RecommendationItemSummary(BaseModel):
    recommendation_id: Optional[int] = None
    condition_name: str
    recommendation_type: str
    recommendation_text: str
    relevance_reason: Optional[str] = None
    source: str


class LifestyleAdviceSummary(BaseModel):
    """Adapter output representing persisted Module 5 Component 3 Lifestyle Advice."""

    available: bool = False
    lifestyle_advice_id: Optional[int] = None
    activity_mode: str = "Not available"
    high_caution: bool = False
    risk_category_received: str = "Not available"
    categories: Dict[str, List[Dict[str, Any]]] = Field(default_factory=dict)
    safety_notice: Optional[str] = None
    limitations: Optional[str] = None
    validation_status: Optional[str] = None


class HealthcareRecommendationsSummary(BaseModel):
    """Adapter output representing persisted Module 5 Component 1 Healthcare Recommendations."""

    available: bool = False
    healthcare_recommendation_id: Optional[int] = None
    emergency_priority: bool = False
    clinical_specification_status: str = "Not available"
    general_care_guidance: List[Dict[str, Any]] = Field(default_factory=list)
    medical_disclaimer: Optional[str] = None


class FollowUpGuidanceSummary(BaseModel):
    """Adapter output representing persisted Module 5 Component 4 Follow-up Guidance."""

    available: bool = False
    follow_up_guidance_id: Optional[int] = None
    emergency_priority: bool = False
    follow_up_interval: str = "Not available"
    urgency_classification: str = "Not available"
    clinician_approved: bool = False
    validation_status: Optional[str] = None
    guidance_points: List[Dict[str, Any]] = Field(default_factory=list)
    medical_disclaimer: Optional[str] = None


class RecommendationsSummary(BaseModel):
    """Adapter output representing Module 5 recommendations."""

    available: bool = False
    preventive_care_id: Optional[int] = None
    status: str = "Not available"
    identified_concerns: List[str] = Field(default_factory=list)
    suggestions: List[RecommendationItemSummary] = Field(default_factory=list)
    status_message: Optional[str] = None
    lifestyle_advice: Optional[LifestyleAdviceSummary] = None
    healthcare_recommendations: Optional[HealthcareRecommendationsSummary] = None
    follow_up_guidance: Optional[FollowUpGuidanceSummary] = None


class HealthReportGenerateRequest(BaseModel):
    """Payload for POST /health-reports/generate."""

    assessment_id: int = Field(..., ge=1)
    prediction_result: Optional[Dict[str, Any]] = None


class HealthReportDetailResponse(BaseModel):
    """Detailed historical view for a specific health report / assessment."""

    report_id: int
    assessment_id: int
    report_date: datetime
    assessment_date: datetime
    patient_profile: PatientProfileSummary
    submitted_symptoms: List[str]
    duration_days: int
    blood_pressure: str
    cholesterol_level: str
    additional_notes: str
    disease_prediction: DiseasePredictionSummary
    risk_assessment: RiskAssessmentSummary
    recommendations: RecommendationsSummary
    medical_disclaimer: str

    @field_validator("report_date", "assessment_date", mode="after")
    @classmethod
    def _normalize_dates(cls, v: datetime) -> datetime:
        return _ensure_utc(v)  # type: ignore[return-value]

    model_config = ConfigDict(from_attributes=True)


class AssessmentHistoryItem(BaseModel):
    """Compact row representing a saved assessment in Assessment History."""

    report_id: Optional[int] = None
    assessment_id: int
    report_date: Optional[datetime] = None
    assessment_date: datetime
    submitted_symptoms: List[str]
    duration_days: int
    disease_prediction_summary: str
    risk_category_summary: str
    severity_level: str
    emergency_detected: Optional[bool] = None
    recommendation_summary: str
    has_generated_report: bool

    @field_validator("report_date", "assessment_date", mode="after")
    @classmethod
    def _normalize_dates(cls, v: Optional[datetime]) -> Optional[datetime]:
        return _ensure_utc(v)


class PaginatedHistoryResponse(BaseModel):
    """Paginated assessment history response (latest assessment first)."""

    page: int
    page_size: int
    total_assessments: int
    total_pages: int
    items: List[AssessmentHistoryItem]


class HealthSummaryResponse(BaseModel):
    """Authenticated patient's overall Health Summary dashboard response."""

    patient_profile: PatientProfileSummary
    total_assessments: int
    total_generated_reports: int
    latest_assessment_date: Optional[datetime] = None
    latest_status: str
    latest_assessment: Optional[HealthReportDetailResponse] = None
    latest_unreported_assessment: Optional[AssessmentHistoryItem] = None
    previous_assessment_dates: List[datetime] = Field(default_factory=list)
    medical_disclaimer: str

    @field_validator("latest_assessment_date", mode="after")
    @classmethod
    def _normalize_latest_date(cls, v: Optional[datetime]) -> Optional[datetime]:
        return _ensure_utc(v)

    @field_validator("previous_assessment_dates", mode="after")
    @classmethod
    def _normalize_previous_dates(cls, values: List[datetime]) -> List[datetime]:
        return [_ensure_utc(v) for v in values]  # type: ignore[misc]
