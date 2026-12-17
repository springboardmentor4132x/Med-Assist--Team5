"""
FastAPI routes for Module 7 — Member 2: Disease Prediction Analytics.

Mounts:
- GET /analytics/disease-distribution
- GET /analytics/summary

Authorization:
- Reuses `get_current_user` and `get_db` from `backend.services.security` when running
  inside the integrated MedAssist AI application.
- Restricts aggregated prediction analytics strictly to verified staff oversight roles
  (`admin`, `doctor`, `clinic`), rejecting unauthenticated (`401`) and `patient` /
  inactive (`403`) requests so personal patient data is never inferred cross-account.
"""

from __future__ import annotations

from datetime import date
from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from module7.disease_prediction_analytics.backend.schemas.analytics_schema import (
    DiseaseDistributionResponse,
    PredictionAnalyticsSummaryResponse,
)
from module7.disease_prediction_analytics.backend.services.prediction_analytics_service import (
    get_disease_distribution,
    get_prediction_summary,
)

ANALYTICS_ALLOWED_ROLES = {"admin", "doctor", "clinic"}

try:
    from backend.services.security import get_current_user, get_db  # type: ignore
except ImportError:
    def get_db() -> Any:  # type: ignore[misc]
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database session dependency is not configured in standalone mode.",
        )

    def get_current_user() -> Any:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
        )


def require_analytics_access(
    current_user: Any = Depends(get_current_user),
) -> Any:
    if current_user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
        )
    if not bool(getattr(current_user, "is_active", True)):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Inactive user account cannot access analytics.",
        )
    role = (getattr(current_user, "role", "") or "").strip().lower()
    if role not in ANALYTICS_ALLOWED_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access restricted to authorized admin, doctor, or clinic accounts.",
        )
    return current_user


router = APIRouter(
    prefix="/analytics",
    tags=["Module 7 - Disease Prediction Analytics"],
)


@router.get(
    "/disease-distribution",
    response_model=DiseaseDistributionResponse,
    status_code=status.HTTP_200_OK,
    summary="Get Disease Prediction Distribution Analytics",
    description=(
        "Returns aggregated counts and percentages of disease predictions by "
        "predicted disease, medical category, and primary model score band over "
        "an optional inclusive UTC date range."
    ),
)
def read_disease_distribution(
    start_date: Optional[date] = Query(
        default=None,
        description="Inclusive UTC start date (YYYY-MM-DD).",
    ),
    end_date: Optional[date] = Query(
        default=None,
        description="Inclusive UTC end date (YYYY-MM-DD).",
    ),
    top_n: int = Query(
        default=20,
        ge=1,
        le=100,
        description="Maximum number of top predicted diseases to return.",
    ),
    db: Session = Depends(get_db),
    _: Any = Depends(require_analytics_access),
) -> DiseaseDistributionResponse:
    return get_disease_distribution(
        db=db,
        start_date=start_date,
        end_date=end_date,
        top_n=top_n,
    )


@router.get(
    "/summary",
    response_model=PredictionAnalyticsSummaryResponse,
    status_code=status.HTTP_200_OK,
    summary="Get Disease Prediction Analytics Summary",
    description=(
        "Returns prediction-only summary counts, top predicted disease/category, "
        "and average model score when numeric scores are stored."
    ),
)
def read_prediction_summary(
    start_date: Optional[date] = Query(
        default=None,
        description="Inclusive UTC start date (YYYY-MM-DD).",
    ),
    end_date: Optional[date] = Query(
        default=None,
        description="Inclusive UTC end date (YYYY-MM-DD).",
    ),
    db: Session = Depends(get_db),
    _: Any = Depends(require_analytics_access),
) -> PredictionAnalyticsSummaryResponse:
    return get_prediction_summary(
        db=db,
        start_date=start_date,
        end_date=end_date,
    )
