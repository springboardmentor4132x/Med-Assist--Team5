from datetime import date, datetime, time, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from ..auth import require_admin
from ..database import get_db

# ---- MAPPING: point these at your real models / timestamp columns ----------
from ..models import DiseasePrediction, RiskAssessment, SymptomAssessment, User

SYMPTOM_TS = SymptomAssessment.created_at
PREDICTION_TS = DiseasePrediction.created_at
RISK_TS = RiskAssessment.created_at
# -----------------------------------------------------------------------------

router = APIRouter(prefix="/analytics", tags=["analytics"])


class SummaryResponse(BaseModel):
    total_users: int
    total_symptom_assessments: int
    total_disease_predictions: int
    total_risk_assessments: int


def _count(model, ts_col, start: Optional[datetime], end: Optional[datetime]):
    """COUNT(*) subquery with optional [start, end) timestamp window."""
    q = select(func.count()).select_from(model)
    if start is not None:
        q = q.where(ts_col >= start)
    if end is not None:
        q = q.where(ts_col < end)
    return q.scalar_subquery()


@router.get("/summary", response_model=SummaryResponse)
def get_summary(
    start_date: Optional[date] = Query(None, description="YYYY-MM-DD, inclusive"),
    end_date: Optional[date] = Query(None, description="YYYY-MM-DD, inclusive"),
    db: Session = Depends(get_db),
    _admin=Depends(require_admin),
) -> SummaryResponse:
    """Aggregated counts only. Date filters apply to assessments, predictions
    and risk assessments. total_users is always the overall registered count."""
    if start_date and end_date and start_date > end_date:
        raise HTTPException(400, "start_date must not be later than end_date")

    start = datetime.combine(start_date, time.min) if start_date else None
    # end_date is inclusive: use the start of the next day as exclusive bound
    end = datetime.combine(end_date + timedelta(days=1), time.min) if end_date else None

    stmt = select(
        select(func.count()).select_from(User).scalar_subquery(),
        _count(SymptomAssessment, SYMPTOM_TS, start, end),
        _count(DiseasePrediction, PREDICTION_TS, start, end),
        _count(RiskAssessment, RISK_TS, start, end),
    )
    try:
        users, symptoms, predictions, risks = db.execute(stmt).one()
    except SQLAlchemyError:
        raise HTTPException(503, "Database unavailable")

    return SummaryResponse(
        total_users=users or 0,
        total_symptom_assessments=symptoms or 0,
        total_disease_predictions=predictions or 0,
        total_risk_assessments=risks or 0,
    )
