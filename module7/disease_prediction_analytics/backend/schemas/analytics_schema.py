"""
Pydantic v2 schemas for Module 7 — Member 2: Disease Prediction Analytics.
Covers disease-wise prediction counts/percentages, category counts, optional
model confidence-score band distributions, and prediction summary statistics.
"""

from __future__ import annotations

from datetime import date, datetime, timezone
from typing import List, Optional

from pydantic import BaseModel, Field, field_validator


def _ensure_utc(value: Optional[datetime]) -> Optional[datetime]:
    if value is not None and isinstance(value, datetime) and value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


class DateFilterMetadata(BaseModel):
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    inclusive: bool = True
    timezone: str = "UTC"


class DiseaseCountItem(BaseModel):
    disease_name: str
    count: int = Field(..., ge=0)
    percentage: float = Field(..., ge=0.0, le=100.0)


class CategoryCountItem(BaseModel):
    category_name: str
    count: int = Field(..., ge=0)
    percentage: float = Field(..., ge=0.0, le=100.0)


class ConfidenceRangeItem(BaseModel):
    range_label: str
    min_percent: Optional[float] = None
    max_percent: Optional[float] = None
    count: int = Field(..., ge=0)
    percentage: float = Field(..., ge=0.0, le=100.0)


class DiseaseDistributionResponse(BaseModel):
    component: str = "disease_prediction_analytics"
    total_predictions: int = Field(..., ge=0)
    distinct_diseases: int = Field(..., ge=0)
    distinct_categories: int = Field(..., ge=0)
    date_filter: DateFilterMetadata
    disease_distribution: List[DiseaseCountItem] = Field(default_factory=list)
    category_distribution: List[CategoryCountItem] = Field(default_factory=list)
    confidence_scores_available: bool
    confidence_scores_available_count: int = Field(..., ge=0)
    confidence_score_scale: str
    confidence_distribution: List[ConfidenceRangeItem] = Field(default_factory=list)
    analytics_scope_notice: str


class PredictionAnalyticsSummaryResponse(BaseModel):
    component: str = "disease_prediction_analytics"
    total_predictions: int = Field(..., ge=0)
    distinct_diseases: int = Field(..., ge=0)
    distinct_categories: int = Field(..., ge=0)
    top_predicted_disease: str
    top_predicted_disease_count: int = Field(..., ge=0)
    top_predicted_disease_percentage: float = Field(..., ge=0.0, le=100.0)
    top_category: str
    top_category_count: int = Field(..., ge=0)
    confidence_scores_available: bool
    confidence_scores_available_count: int = Field(..., ge=0)
    average_model_score_percent: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    latest_prediction_at: Optional[datetime] = None
    date_filter: DateFilterMetadata
    analytics_scope_notice: str

    @field_validator("latest_prediction_at", mode="after")
    @classmethod
    def _normalize_latest(cls, value: Optional[datetime]) -> Optional[datetime]:
        return _ensure_utc(value)
