"""
FastAPI routes for Module 4: Emergency Case Identification.
"""

from datetime import datetime, timezone
import json
import logging
from typing import List, Optional

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from backend.database.models import EmergencyAssessment, PatientSymptom, User
from module4.emergency_case_identification.backend.schemas.emergency_schema import (
    EmergencyAssessmentHistoryItem,
    EmergencyIdentifyRequest,
    EmergencyIdentifyResponse,
    EmergencyRulesListResponse,
)
from module4.emergency_case_identification.backend.services.emergency_identifier import (
    get_documented_emergency_rules,
    identify_emergency_cases,
)
from backend.services.security import (
    get_current_user,
    get_db,
    get_optional_current_user,
)

logger = logging.getLogger("medassist.emergency")

router = APIRouter(
    prefix="/api/emergency",
    tags=["Emergency Case Identification"],
)


def _resolve_linked_symptom_id(
    db: Session,
    patient_symptom_id: Optional[int],
    user_id: Optional[int],
) -> Optional[int]:
    """Returns patient_symptom_id only if it exists and is accessible to the user."""
    if patient_symptom_id is None:
        return None
    query = db.query(PatientSymptom).filter(PatientSymptom.id == patient_symptom_id)
    if user_id is not None:
        query = query.filter(PatientSymptom.user_id == user_id)
    record = query.first()
    return record.id if record else None


@router.post(
    "/identify",
    response_model=EmergencyIdentifyResponse,
    status_code=status.HTTP_200_OK,
    summary="Identify Emergency Warning Symptoms",
    description=(
        "Evaluates submitted symptoms independently of ML predictions against "
        "documented life-threatening emergency warning rules."
    ),
)
def identify_emergency(
    payload: EmergencyIdentifyRequest,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user),
) -> EmergencyIdentifyResponse:
    result = identify_emergency_cases(payload.symptoms)
    assessed_at = datetime.now(timezone.utc)
    assessment_id: Optional[int] = None

    try:
        user_id = current_user.id if current_user else None
        linked_symptom_id = _resolve_linked_symptom_id(
            db,
            payload.patient_symptom_id,
            user_id,
        )

        record = EmergencyAssessment(
            user_id=user_id,
            patient_symptom_id=linked_symptom_id,
            submitted_symptoms=json.dumps(result["submitted_symptoms"]),
            emergency_detected=result["emergency_detected"],
            emergency_level=result["emergency_level"],
            matched_symptoms=json.dumps(result["matched_symptoms"]),
            message=result["message"],
            created_at=assessed_at,
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        assessment_id = record.id
        assessed_at = record.created_at
    except Exception as exc:
        db.rollback()
        # Never suppress a critical emergency warning if persistence fails.
        logger.warning("Failed to persist emergency assessment record: %s", exc)

    return EmergencyIdentifyResponse(
        assessment_id=assessment_id,
        emergency_detected=result["emergency_detected"],
        emergency_level=result["emergency_level"],
        submitted_symptoms=result["submitted_symptoms"],
        matched_symptoms=result["matched_symptoms"],
        matched_rules=result["matched_rules"],
        message=result["message"],
        safety_notice=result["safety_notice"],
        assessed_at=assessed_at,
    )


@router.get(
    "/rules",
    response_model=EmergencyRulesListResponse,
    status_code=status.HTTP_200_OK,
    summary="List Documented Emergency Warning Rules",
    description="Returns the documented emergency warning indicators for clinical review.",
)
def list_emergency_rules() -> EmergencyRulesListResponse:
    rules = get_documented_emergency_rules()
    return EmergencyRulesListResponse(
        total_rules=len(rules),
        rules=rules,
        clinical_review_note=(
            "Predefined rule-based safety indicators intended for screening only. "
            "Subject to periodic review by qualified healthcare professionals."
        ),
    )


@router.get(
    "/history",
    response_model=List[EmergencyAssessmentHistoryItem],
    status_code=status.HTTP_200_OK,
    summary="Get Emergency Assessment History",
    description="Returns emergency identification records belonging to the authenticated user.",
)
def get_emergency_history(
    limit: int = 10,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> List[EmergencyAssessmentHistoryItem]:
    safe_limit = max(1, min(limit, 50))
    records = (
        db.query(EmergencyAssessment)
        .filter(EmergencyAssessment.user_id == current_user.id)
        .order_by(EmergencyAssessment.id.desc())
        .limit(safe_limit)
        .all()
    )

    return [
        EmergencyAssessmentHistoryItem(
            assessment_id=rec.id,
            user_id=rec.user_id,
            patient_symptom_id=rec.patient_symptom_id,
            submitted_symptoms=json.loads(rec.submitted_symptoms),
            emergency_detected=rec.emergency_detected,
            emergency_level=rec.emergency_level,
            matched_symptoms=json.loads(rec.matched_symptoms),
            message=rec.message,
            assessed_at=rec.created_at,
        )
        for rec in records
    ]
