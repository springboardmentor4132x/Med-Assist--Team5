
import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.database.models import (
    PatientSymptom,
    RiskAssessment,
    User,
)
from backend.services.security import get_current_user, get_db
from backend.services.symptom_correlation import (
    analyze_symptom_correlations,
)


router = APIRouter(
    prefix="/api/symptom-analysis",
    tags=["Module 2 - Symptom Analysis"],
)


def parse_stored_symptoms(value):
    """Safely convert stored JSON symptoms into a list."""

    try:
        symptoms = json.loads(value)
    except (TypeError, json.JSONDecodeError):
        raise HTTPException(
            status_code=422,
            detail="Stored symptom data has an invalid format.",
        )

    if not isinstance(symptoms, list) or not all(
        isinstance(item, str) for item in symptoms
    ):
        raise HTTPException(
            status_code=422,
            detail="Stored symptoms must be a list of strings.",
        )

    return symptoms


def serialize_date(value):
    return value.isoformat() if value else None


def get_risk_history(db, user_id, patient_symptom_ids):
    """Retrieve risk assessments belonging to this patient."""

    if not patient_symptom_ids:
        return {}

    assessments = (
        db.query(RiskAssessment)
        .filter(
            RiskAssessment.user_id == user_id,
            RiskAssessment.patient_symptom_id.in_(
                patient_symptom_ids
            ),
        )
        .order_by(RiskAssessment.created_at.desc())
        .all()
    )

    result = {}

    for assessment in assessments:
        result.setdefault(
            assessment.patient_symptom_id, []
        ).append({
            "severity_level": assessment.severity_level,
            "risk_score": assessment.risk_score,
            "risk_category": assessment.risk_category,
            "emergency_flag": assessment.emergency_flag,
            "assessment_date": serialize_date(
                assessment.created_at
            ),
        })

    return result


@router.post("/{patient_symptom_id}/correlate")
def correlate_patient_symptoms(
    patient_symptom_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Only patient accounts can request their own analysis.
    if (current_user.role or "").lower() != "patient":
        raise HTTPException(
            status_code=403,
            detail="Only patient accounts can access this analysis.",
        )

    # Verify ownership of the current symptom record.
    current_record = (
        db.query(PatientSymptom)
        .filter(
            PatientSymptom.id == patient_symptom_id,
            PatientSymptom.user_id == current_user.id,
        )
        .first()
    )

    if not current_record:
        raise HTTPException(
            status_code=404,
            detail="Symptom record not found for this patient.",
        )

    current_symptoms = parse_stored_symptoms(
        current_record.symptoms
    )

    # Analyze the current submission using dataset features only.
    try:
        correlation_result = analyze_symptom_correlations(
            current_symptoms
        )
    except FileNotFoundError:
        raise HTTPException(
            status_code=503,
            detail="The symptom correlation dataset is unavailable.",
        )
    except ValueError as error:
        raise HTTPException(
            status_code=500,
            detail=str(error),
        )

    # Retrieve previous symptom records for this patient.
    previous_records = (
        db.query(PatientSymptom)
        .filter(
            PatientSymptom.user_id == current_user.id,
            PatientSymptom.id != current_record.id,
        )
        .order_by(PatientSymptom.created_at.desc())
        .limit(5)
        .all()
    )

    previous_ids = [record.id for record in previous_records]

    # Retrieve current and historical risk assessments.
    risk_ids = [current_record.id] + previous_ids

    risk_history = get_risk_history(
        db,
        current_user.id,
        risk_ids,
    )

    current_history = risk_history.get(
        current_record.id, []
    )

    previous_history = []

    for record in previous_records:
        previous_history.append({
            "patient_symptom_id": record.id,
            "symptoms": parse_stored_symptoms(
                record.symptoms
            ),
            "duration_days": record.duration_days,
            "submission_date": serialize_date(
                record.created_at
            ),
            "risk_assessments": risk_history.get(
                record.id, []
            ),
        })

    return {
        "status": "success",
        "patient_id": current_user.id,
        "current_assessment": {
            "patient_symptom_id": current_record.id,
            "symptoms": current_symptoms,
            "duration_days": current_record.duration_days,
            "submission_date": serialize_date(
                current_record.created_at
            ),
            "risk_assessments": current_history,
        },
        "correlation_analysis": correlation_result,
        "medical_history": {
            "previous_assessment_count": len(
                previous_records
            ),
            "previous_assessments": previous_history,
        },
        "module_status": {
            "symptom_validation": "completed_at_submission",
            "dataset_correlation": "completed",
            "medical_history_integration": "completed",
            "disease_prediction": (
                "separate_module_3_operation"
            ),
        },
        "notice": (
            "Dataset associations are statistical observations, "
            "not diagnoses or proof of causation. This system "
            "does not replace professional medical assessment."
        ),
    }
