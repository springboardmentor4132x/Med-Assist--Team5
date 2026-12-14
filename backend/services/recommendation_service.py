"""
MedAssist AI - Module 5: Recommendation Business & Integration Service.

Coordinates:
- User ownership & authorization checks (always using authenticated `current_user.id`)
- Integration adapters for Module 3 (Disease Prediction) & Module 4 (Risk Assessment)
- Execution of the rule-based Recommendation Engine
- Deduplicated database persistence (`user_recommendations` &
  `treatment_recommendation_sessions`)
- Retrieval by assessment ID and user recommendation history
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
from typing import Any, Dict, List, Optional, Tuple

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from backend.database.models import (
    EmergencyAssessment,
    PatientSymptom,
    RiskAssessment,
    TreatmentRecommendationSession,
    User,
    UserRecommendation,
)
from backend.schemas.recommendations import (
    RecommendationGenerateRequest,
    RecommendationHistoryItem,
    RecommendationHistoryResponse,
    RecommendationResponse,
)
from backend.services.expanded_predict import (
    predict_outcome as predict_expanded_diseases,
)
from backend.services.recommendation_engine import (
    EngineAssessmentContext,
    run_recommendation_engine,
)
from backend.services.severity_evaluator import evaluate_severity
from module4.emergency_case_identification.backend.services.emergency_identifier import (
    identify_emergency_cases,
)
from module4.risk_assessment_integration.backend.services.risk_categorizer import (
    categorize_risk,
)
from module4.risk_assessment_integration.backend.services.risk_score_calculator import (
    calculate_risk_score,
)


def _parse_json_list(raw_value: Optional[str]) -> List[str]:
    if not raw_value:
        return []
    if isinstance(raw_value, list):
        return [str(item).strip() for item in raw_value if str(item).strip()]
    try:
        parsed = json.loads(raw_value)
        if isinstance(parsed, list):
            return [str(item).strip() for item in parsed if str(item).strip()]
    except (json.JSONDecodeError, TypeError):
        pass
    return []


def _parse_json_dict(raw_value: Optional[str]) -> Dict[str, Any]:
    if not raw_value:
        return {}
    if isinstance(raw_value, dict):
        return raw_value
    try:
        parsed = json.loads(raw_value)
        if isinstance(parsed, dict):
            return parsed
    except (json.JSONDecodeError, TypeError):
        pass
    return {}


def _resolve_authorized_assessment(
    db: Session,
    user: User,
    assessment_id: Optional[int],
    patient_symptom_id: Optional[int] = None,
    risk_assessment_id: Optional[int] = None,
) -> Tuple[Optional[PatientSymptom], Optional[RiskAssessment]]:
    """
    Resolve and verify ownership of `PatientSymptom` and `RiskAssessment`.

    Handles callers passing either a `PatientSymptom.id` or a `RiskAssessment.id`
    as `assessment_id`. Always checks ownership against `user.id`.
    """
    patient_record: Optional[PatientSymptom] = None
    risk_record: Optional[RiskAssessment] = None

    if risk_assessment_id is not None:
        risk_record = (
            db.query(RiskAssessment)
            .filter(RiskAssessment.id == risk_assessment_id)
            .first()
        )
        if risk_record is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Risk assessment #{risk_assessment_id} was not found.",
            )
        if risk_record.user_id != user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not authorized to access another user's assessment.",
            )
        patient_symptom_id = patient_symptom_id or risk_record.patient_symptom_id

    target_patient_id = patient_symptom_id or assessment_id

    if target_patient_id is not None:
        patient_record = (
            db.query(PatientSymptom)
            .filter(PatientSymptom.id == target_patient_id)
            .first()
        )
        if patient_record is not None:
            if patient_record.user_id != user.id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="You are not authorized to access another user's assessment.",
                )
        elif assessment_id is not None and risk_record is None:
            # Fallback: check whether `assessment_id` refers to `RiskAssessment.id`.
            risk_record = (
                db.query(RiskAssessment)
                .filter(RiskAssessment.id == assessment_id)
                .first()
            )
            if risk_record is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Assessment #{assessment_id} was not found.",
                )
            if risk_record.user_id != user.id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="You are not authorized to access another user's assessment.",
                )
            patient_record = (
                db.query(PatientSymptom)
                .filter(PatientSymptom.id == risk_record.patient_symptom_id)
                .first()
            )
            if patient_record is not None and patient_record.user_id != user.id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="You are not authorized to access another user's assessment.",
                )
        elif patient_symptom_id is not None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Patient assessment #{patient_symptom_id} was not found.",
            )

    if patient_record is not None and risk_record is None:
        risk_record = (
            db.query(RiskAssessment)
            .filter(
                RiskAssessment.patient_symptom_id == patient_record.id,
                RiskAssessment.user_id == user.id,
            )
            .order_by(RiskAssessment.id.desc())
            .first()
        )

    return patient_record, risk_record


def _build_module4_context(
    db: Session,
    user: User,
    patient_record: Optional[PatientSymptom],
    risk_record: Optional[RiskAssessment],
    raw_risk: Optional[Dict[str, Any]],
    symptoms: List[str],
    age: Optional[int],
    duration_days: Optional[int],
    blood_pressure: Optional[str],
    cholesterol_level: Optional[str],
) -> Dict[str, Any]:
    """
    Extract Module 4 risk & emergency signals from supplied payload, stored
    `RiskAssessment` / `EmergencyAssessment` records, or Module 4 services.
    """
    if raw_risk and any(
        raw_risk.get(k) is not None
        for k in ("risk_category", "risk_level", "severity_level", "emergency_detected")
    ):
        return {
            "risk_assessment_id": raw_risk.get("assessment_id") or (risk_record.id if risk_record else None),
            "risk_category": raw_risk.get("risk_category") or raw_risk.get("risk_level"),
            "risk_score": raw_risk.get("risk_score"),
            "severity_level": raw_risk.get("severity_level"),
            "emergency_detected": bool(raw_risk.get("emergency_detected", False)),
            "emergency_level": raw_risk.get("emergency_level"),
            "matched_symptoms": (
                raw_risk.get("matched_emergency_symptoms")
                or raw_risk.get("matched_symptoms")
                or []
            ),
        }

    if risk_record is not None:
        details = _parse_json_dict(risk_record.assessment_details)
        emergency_details = details.get("emergency_assessment") or {}
        return {
            "risk_assessment_id": risk_record.id,
            "risk_category": risk_record.risk_category,
            "risk_score": risk_record.risk_score,
            "severity_level": risk_record.severity_level,
            "emergency_detected": bool(risk_record.emergency_flag),
            "emergency_level": emergency_details.get("emergency_level"),
            "matched_symptoms": emergency_details.get("matched_symptoms", []),
        }

    # Check stored EmergencyAssessment if present
    linked_emergency = None
    if patient_record is not None:
        linked_emergency = (
            db.query(EmergencyAssessment)
            .filter(
                EmergencyAssessment.patient_symptom_id == patient_record.id,
                EmergencyAssessment.user_id == user.id,
            )
            .order_by(EmergencyAssessment.id.desc())
            .first()
        )

    if not symptoms:
        return {
            "risk_assessment_id": None,
            "risk_category": None,
            "risk_score": None,
            "severity_level": None,
            "emergency_detected": bool(linked_emergency.emergency_detected) if linked_emergency else False,
            "emergency_level": linked_emergency.emergency_level if linked_emergency else None,
            "matched_symptoms": _parse_json_list(linked_emergency.matched_symptoms) if linked_emergency else [],
        }

    # Run existing Module 4 services cleanly via adapter
    safe_duration = duration_days if (duration_days and duration_days >= 1) else 1
    safe_age = age if age is not None else 30
    severity_res = evaluate_severity(symptoms, safe_duration)
    emergency_res = identify_emergency_cases(symptoms)
    score_res = calculate_risk_score(
        symptoms=symptoms,
        duration_days=safe_duration,
        age=safe_age,
        blood_pressure=blood_pressure or "Normal",
        cholesterol_level=cholesterol_level or "Normal",
        severity_level=severity_res["severity_level"],
    )
    category_res = categorize_risk(score_res["risk_score"])

    return {
        "risk_assessment_id": None,
        "risk_category": category_res["risk_category"],
        "risk_score": score_res["risk_score"],
        "severity_level": severity_res["severity_level"],
        "emergency_detected": bool(emergency_res["emergency_detected"]),
        "emergency_level": emergency_res.get("emergency_level"),
        "matched_symptoms": emergency_res.get("matched_symptoms", []),
    }


def _build_module3_context(
    raw_prediction: Optional[Dict[str, Any]],
    symptoms: List[str],
    age: Optional[int],
    gender: Optional[str],
    blood_pressure: Optional[str],
    cholesterol_level: Optional[str],
) -> Dict[str, Any]:
    """
    Extract Module 3 disease prediction data from payload or run the existing
    `expanded_predict.predict_outcome` service adapter on stored assessment data.
    """
    if raw_prediction:
        pred_block = raw_prediction.get("prediction_result") or raw_prediction
        primary = pred_block.get("primary_prediction") or {}
        predicted_condition = (
            pred_block.get("prediction")
            or pred_block.get("predicted_disease")
            or pred_block.get("condition")
            or primary.get("disease")
        )
        confidence = (
            pred_block.get("confidence")
            or pred_block.get("confidence_tier")
            or primary.get("confidence_tier")
        )
        confidence_score = (
            pred_block.get("confidence_score")
            if pred_block.get("confidence_score") is not None
            else primary.get("raw_model_probability")
        )
        return {
            "predicted_condition": predicted_condition,
            "prediction_confidence": confidence,
            "confidence_score": confidence_score,
            "prediction_outcome": pred_block.get("prediction_outcome"),
            "top_predictions": pred_block.get("top_predictions", []),
        }

    if not symptoms:
        return {
            "predicted_condition": None,
            "prediction_confidence": None,
            "confidence_score": None,
            "prediction_outcome": "unknown",
            "top_predictions": [],
        }

    safe_gender = (gender or "Female").strip().capitalize()
    if safe_gender not in {"Male", "Female"}:
        safe_gender = "Female"
    safe_bp = (blood_pressure or "Normal").strip().capitalize()
    if safe_bp not in {"Low", "Normal", "High"}:
        safe_bp = "Normal"
    safe_chol = (cholesterol_level or "Normal").strip().capitalize()
    if safe_chol not in {"Low", "Normal", "High"}:
        safe_chol = "Normal"

    pred_block = predict_expanded_diseases(
        {
            "age": age if age is not None else 30,
            "gender": safe_gender,
            "symptoms": symptoms,
            "blood_pressure": safe_bp,
            "cholesterol_level": safe_chol,
        }
    )
    primary = pred_block.get("primary_prediction") or {}
    return {
        "predicted_condition": pred_block.get("prediction") or pred_block.get("predicted_disease"),
        "prediction_confidence": pred_block.get("confidence") or primary.get("confidence_tier"),
        "confidence_score": primary.get("raw_model_probability"),
        "prediction_outcome": None,
        "top_predictions": pred_block.get("top_predictions", []),
    }


def _persist_recommendations(
    db: Session,
    user: User,
    assessment_id: Optional[int],
    risk_assessment_id: Optional[int],
    engine_output: Dict[str, Any],
) -> None:
    """
    Persist deduplicated `UserRecommendation` links and `TreatmentRecommendationSession`
    snapshot when an `assessment_id` (`PatientSymptom.id`) is associated.
    """
    if assessment_id is None:
        return

    kb_links: List[Tuple[int, str]] = engine_output.get("_selected_kb_links", [])
    generated_at: datetime = engine_output["generated_at"]

    # Build clean serializable snapshot without internal tracking keys
    serializable = {k: v for k, v in engine_output.items() if not k.startswith("_")}
    payload_json = json.dumps(serializable, default=str)

    prediction_block = engine_output.get("prediction") or {}
    risk_block = engine_output.get("risk_assessment") or {}

    existing_session = (
        db.query(TreatmentRecommendationSession)
        .filter(
            TreatmentRecommendationSession.user_id == user.id,
            TreatmentRecommendationSession.assessment_id == assessment_id,
        )
        .first()
    )

    if existing_session is not None:
        existing_session.risk_assessment_id = risk_assessment_id
        existing_session.predicted_condition = prediction_block.get("condition")
        existing_session.prediction_confidence = (
            str(prediction_block.get("confidence"))
            if prediction_block.get("confidence") is not None
            else None
        )
        existing_session.is_confirmed = bool(prediction_block.get("is_confirmed", False))
        existing_session.is_uncertain = bool(prediction_block.get("is_uncertain", False))
        existing_session.risk_level = risk_block.get("risk_level")
        existing_session.severity_level = risk_block.get("severity_level")
        existing_session.emergency_detected = bool(risk_block.get("emergency_detected", False))
        existing_session.response_payload = payload_json
        existing_session.generated_at = generated_at
        existing_session.updated_at = datetime.now(timezone.utc)
    else:
        db.add(
            TreatmentRecommendationSession(
                user_id=user.id,
                assessment_id=assessment_id,
                risk_assessment_id=risk_assessment_id,
                predicted_condition=prediction_block.get("condition"),
                prediction_confidence=(
                    str(prediction_block.get("confidence"))
                    if prediction_block.get("confidence") is not None
                    else None
                ),
                is_confirmed=bool(prediction_block.get("is_confirmed", False)),
                is_uncertain=bool(prediction_block.get("is_uncertain", False)),
                risk_level=risk_block.get("risk_level"),
                severity_level=risk_block.get("severity_level"),
                emergency_detected=bool(risk_block.get("emergency_detected", False)),
                response_payload=payload_json,
                generated_at=generated_at,
                updated_at=generated_at,
            )
        )

    # Replace user_recommendations rows for this (user_id, assessment_id) to avoid duplicates
    db.query(UserRecommendation).filter(
        UserRecommendation.user_id == user.id,
        UserRecommendation.assessment_id == assessment_id,
    ).delete(synchronize_session=False)

    for rec_id, rec_type in kb_links:
        db.add(
            UserRecommendation(
                user_id=user.id,
                assessment_id=assessment_id,
                risk_assessment_id=risk_assessment_id,
                recommendation_id=rec_id,
                recommendation_type=rec_type,
                generated_at=generated_at,
            )
        )

    db.commit()


def generate_treatment_recommendations(
    db: Session,
    user: User,
    payload: RecommendationGenerateRequest,
) -> RecommendationResponse:
    """
    Generate, validate, and persist Module 5 treatment recommendations using
    Module 3 and Module 4 assessment data for the authenticated user.
    """
    patient_dict = dict(payload.patient or {})
    resolved_patient_id = (
        payload.patient_symptom_id
        or payload.assessment_id
        or patient_dict.get("patient_symptom_id")
        or patient_dict.get("assessment_id")
        or patient_dict.get("patient_id")
    )

    patient_record, risk_record = _resolve_authorized_assessment(
        db=db,
        user=user,
        assessment_id=resolved_patient_id,
        patient_symptom_id=payload.patient_symptom_id,
        risk_assessment_id=payload.risk_assessment_id,
    )

    # Extract symptoms and vitals from stored DB record first, falling back to patient dict
    symptoms: List[str] = []
    if patient_record is not None:
        symptoms = _parse_json_list(patient_record.symptoms)
    if not symptoms and patient_dict.get("symptoms"):
        raw_syms = patient_dict["symptoms"]
        if isinstance(raw_syms, list):
            symptoms = [str(s).strip() for s in raw_syms if str(s).strip()]

    age = patient_record.age if patient_record is not None else patient_dict.get("age")
    gender = patient_record.gender if patient_record is not None else patient_dict.get("gender")
    duration_days = (
        patient_record.duration_days
        if patient_record is not None
        else patient_dict.get("duration_days")
    )
    blood_pressure = (
        patient_record.blood_pressure
        if patient_record is not None
        else patient_dict.get("blood_pressure")
    )
    cholesterol_level = (
        patient_record.cholesterol_level
        if patient_record is not None
        else patient_dict.get("cholesterol_level")
    )

    if not symptoms and payload.prediction is None and payload.risk_assessment is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Assessment contains insufficient symptom or prediction data to generate recommendations.",
        )

    effective_assessment_id = (
        patient_record.id if patient_record is not None else resolved_patient_id
    )

    mod3 = _build_module3_context(
        raw_prediction=payload.prediction,
        symptoms=symptoms,
        age=age,
        gender=gender,
        blood_pressure=blood_pressure,
        cholesterol_level=cholesterol_level,
    )
    mod4 = _build_module4_context(
        db=db,
        user=user,
        patient_record=patient_record,
        risk_record=risk_record,
        raw_risk=payload.risk_assessment,
        symptoms=symptoms,
        age=age,
        duration_days=duration_days,
        blood_pressure=blood_pressure,
        cholesterol_level=cholesterol_level,
    )

    ctx = EngineAssessmentContext(
        assessment_id=effective_assessment_id,
        risk_assessment_id=mod4.get("risk_assessment_id"),
        age=age,
        gender=gender,
        symptoms=symptoms,
        duration_days=duration_days,
        blood_pressure=blood_pressure,
        cholesterol_level=cholesterol_level,
        predicted_condition=mod3.get("predicted_condition"),
        prediction_confidence=mod3.get("prediction_confidence"),
        confidence_score=mod3.get("confidence_score"),
        prediction_outcome=mod3.get("prediction_outcome"),
        top_predictions=mod3.get("top_predictions", []),
        risk_level=mod4.get("risk_category") or "Low",
        risk_score=mod4.get("risk_score"),
        severity_level=mod4.get("severity_level"),
        emergency_detected=bool(mod4.get("emergency_detected", False)),
        emergency_level=mod4.get("emergency_level"),
        matched_emergency_symptoms=mod4.get("matched_symptoms", []),
    )

    engine_output = run_recommendation_engine(db=db, user=user, ctx=ctx)

    # Persist only when linked to a valid stored PatientSymptom assessment
    if patient_record is not None:
        _persist_recommendations(
            db=db,
            user=user,
            assessment_id=patient_record.id,
            risk_assessment_id=mod4.get("risk_assessment_id"),
            engine_output=engine_output,
        )

    clean_payload = {k: v for k, v in engine_output.items() if not k.startswith("_")}
    return RecommendationResponse.model_validate(clean_payload)


def get_recommendations_for_assessment(
    db: Session,
    user: User,
    assessment_id: int,
) -> RecommendationResponse:
    """
    Retrieve saved recommendations for `assessment_id` (`PatientSymptom.id` or
    `RiskAssessment.id`) belonging strictly to the authenticated user.
    """
    patient_record, risk_record = _resolve_authorized_assessment(
        db=db,
        user=user,
        assessment_id=assessment_id,
    )

    target_assessment_id = patient_record.id if patient_record is not None else assessment_id

    session_row = (
        db.query(TreatmentRecommendationSession)
        .filter(
            TreatmentRecommendationSession.user_id == user.id,
            TreatmentRecommendationSession.assessment_id == target_assessment_id,
        )
        .first()
    )

    if session_row is None and risk_record is not None:
        session_row = (
            db.query(TreatmentRecommendationSession)
            .filter(
                TreatmentRecommendationSession.user_id == user.id,
                TreatmentRecommendationSession.risk_assessment_id == risk_record.id,
            )
            .first()
        )

    if session_row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No treatment recommendations have been generated for assessment #{assessment_id}.",
        )

    payload_dict = _parse_json_dict(session_row.response_payload)
    return RecommendationResponse.model_validate(payload_dict)


def _count_recommendations(payload_dict: Dict[str, Any]) -> int:
    recs = payload_dict.get("recommendations") or {}
    lifestyle = recs.get("lifestyle") or {}
    return (
        len(recs.get("healthcare") or [])
        + len(recs.get("preventive_care") or [])
        + len(recs.get("follow_up") or [])
        + len(lifestyle.get("diet") or [])
        + len(lifestyle.get("physical_activity") or [])
        + len(lifestyle.get("sleep") or [])
        + len(lifestyle.get("general_wellness") or [])
    )


def get_user_recommendation_history(
    db: Session,
    user: User,
    limit: int = 50,
) -> RecommendationHistoryResponse:
    """Retrieve the authenticated user's previous recommendation sessions."""
    sessions = (
        db.query(TreatmentRecommendationSession)
        .filter(TreatmentRecommendationSession.user_id == user.id)
        .order_by(TreatmentRecommendationSession.generated_at.desc(), TreatmentRecommendationSession.id.desc())
        .limit(limit)
        .all()
    )

    items: List[RecommendationHistoryItem] = []
    for row in sessions:
        payload_dict = _parse_json_dict(row.response_payload)
        parsed_response = (
            RecommendationResponse.model_validate(payload_dict) if payload_dict else None
        )
        items.append(
            RecommendationHistoryItem(
                session_id=row.id,
                assessment_id=row.assessment_id,
                risk_assessment_id=row.risk_assessment_id,
                predicted_condition=row.predicted_condition,
                prediction_confidence=row.prediction_confidence,
                is_confirmed=bool(row.is_confirmed),
                is_uncertain=bool(row.is_uncertain),
                risk_level=row.risk_level,
                severity_level=row.severity_level,
                emergency_detected=bool(row.emergency_detected),
                generated_at=row.generated_at,
                recommendation_count=_count_recommendations(payload_dict),
                response_payload=parsed_response,
            )
        )

    return RecommendationHistoryResponse(total=len(items), history=items)
