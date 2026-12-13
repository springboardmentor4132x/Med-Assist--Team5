import json
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from backend.database.models import PatientSymptom, RiskAssessment
from backend.services.security import get_db, get_current_user
from backend.services.severity_evaluator import evaluate_severity

from module4.emergency_case_identification.backend.services.emergency_identifier import (
    identify_emergency_cases,
)

from module4.risk_assessment_integration.backend.services.risk_score_calculator import (
    calculate_risk_score,
)

from module4.risk_assessment_integration.backend.services.risk_categorizer import (
    categorize_risk,
)

from module4.risk_assessment_integration.backend.risk_assessment_schema import (
    RiskAssessmentRequest,
    RiskAssessmentResponse,
)


router = APIRouter(
    prefix="/api/risk",
    tags=["Risk Assessment"],
)


@router.post(
    "/assessment",
    response_model=RiskAssessmentResponse,
)
def create_risk_assessment(
    request: RiskAssessmentRequest,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    patient_record = (
        db.query(PatientSymptom)
        .filter(
            PatientSymptom.id == request.patient_symptom_id,
            PatientSymptom.user_id == current_user.id,
        )
        .first()
    )

    if patient_record is None:
        raise HTTPException(
            status_code=404,
            detail="Patient symptom record not found.",
        )

    try:
        symptoms = json.loads(patient_record.symptoms)
    except (json.JSONDecodeError, TypeError):
        raise HTTPException(
            status_code=400,
            detail="Stored symptom data is invalid.",
        )

    if not isinstance(symptoms, list):
        raise HTTPException(
            status_code=400,
            detail="Stored symptoms must be a list.",
        )

    try:
        # Member 1: Existing severity evaluation
        severity_result = evaluate_severity(
            symptoms,
            patient_record.duration_days,
        )

        # Member 3: Existing emergency identification
        emergency_result = identify_emergency_cases(symptoms)

        # Member 2: Educational prototype score calculation
        score_result = calculate_risk_score(
            symptoms=symptoms,
            duration_days=patient_record.duration_days,
            age=patient_record.age,
            blood_pressure=patient_record.blood_pressure or "Normal",
            cholesterol_level=patient_record.cholesterol_level or "Normal",
            severity_level=severity_result["severity_level"],
        )

        # Member 4: Educational prototype categorization
        category_result = categorize_risk(
            score_result["risk_score"]
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )

    risk_score = score_result["risk_score"]
    risk_category = category_result["risk_category"]

    assessment_details = {
        "severity_assessment": severity_result,
        "emergency_assessment": emergency_result,
        "risk_score_assessment": score_result,
        "risk_categorization": category_result,
        "assessment_notice": (
            "Educational prototype only. "
            "Not clinically validated and not for diagnosis or triage."
        ),
    }

    new_assessment = RiskAssessment(
        user_id=current_user.id,
        patient_symptom_id=patient_record.id,
        severity_level=severity_result["severity_level"],
        risk_score=risk_score,
        risk_category=risk_category,
        emergency_flag=emergency_result["emergency_detected"],
        assessment_details=json.dumps(assessment_details),
    )

    try:
        db.add(new_assessment)
        db.commit()
        db.refresh(new_assessment)
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Failed to save risk assessment.",
        )

    combined_notice = " ".join(
        [
            severity_result["assessment_notice"],
            emergency_result["safety_notice"],
            score_result["calculation_notice"],
            category_result["categorization_notice"],
        ]
    )

    return RiskAssessmentResponse(
        assessment_id=new_assessment.id,
        patient_symptom_id=patient_record.id,
        severity_level=severity_result["severity_level"],
        symptom_count=severity_result["symptom_count"],
        duration_days=severity_result["duration_days"],
        risk_score=risk_score,
        risk_category=risk_category,
        risk_score_breakdown=score_result["score_breakdown"],
        category_explanation=category_result["category_explanation"],
        emergency_detected=emergency_result["emergency_detected"],
        emergency_level=emergency_result["emergency_level"],
        matched_symptoms=emergency_result["matched_symptoms"],
        emergency_message=emergency_result["message"],
        assessment_notice=combined_notice,
    )


@router.get("/history")
def get_risk_assessment_history(
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    records = (
        db.query(RiskAssessment)
        .filter(RiskAssessment.user_id == current_user.id)
        .order_by(RiskAssessment.created_at.desc())
        .limit(limit)
        .all()
    )

    history: List[dict] = []

    for record in records:
        try:
            details = json.loads(record.assessment_details or "{}")
        except (json.JSONDecodeError, TypeError):
            details = {}

        history.append(
            {
                "assessment_id": record.id,
                "patient_symptom_id": record.patient_symptom_id,
                "severity_level": record.severity_level,
                "risk_score": record.risk_score,
                "risk_category": record.risk_category,
                "emergency_flag": record.emergency_flag,
                "assessment_details": details,
                "created_at": record.created_at,
            }
        )

    return {
        "count": len(history),
        "assessments": history,
    }
