"""
Read-only upstream adapters for Module 6.
Retrieves and normalizes actual stored data from Modules 1-5 without regenerating
or fabricating predictions, risk scores, or recommendations.

Decoupled from hard imports of unmerged Module 4 / Module 5 ORM models: optional
upstream tables are queried safely only when present in the active database.
"""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional, Sequence

from sqlalchemy import inspect, text
from sqlalchemy.orm import Session

from backend.app.models.profile import PatientProfile
from backend.database.models import (
    DiseasePrediction,
    PatientSymptom,
    User,
)
from module6.health_reports.backend.schemas.health_report_schema import (
    DiseasePredictionSummary,
    FollowUpGuidanceSummary,
    HealthcareRecommendationsSummary,
    LifestyleAdviceSummary,
    PatientProfileSummary,
    PredictionMatchItem,
    RecommendationItemSummary,
    RecommendationsSummary,
    RiskAssessmentSummary,
)


def parse_json_list(raw_value: Optional[str]) -> List[str]:
    if not raw_value:
        return []
    try:
        parsed = json.loads(raw_value)
        if isinstance(parsed, list):
            return [str(item) for item in parsed if str(item).strip()]
    except (json.JSONDecodeError, TypeError):
        pass
    return []


def _fetch_optional_upstream_row(
    db: Session,
    table_name: str,
    desired_columns: Sequence[str],
    *,
    user_id: int,
    assessment_col: str,
    assessment_id: int,
    row_id: Optional[int] = None,
) -> Optional[Dict[str, Any]]:
    """
    Safely inspects whether `table_name` exists in the active DB and fetches the
    latest row owned by `user_id` matching `row_id` or `assessment_id`.
    Returns None when the table is absent or no matching row exists.
    """
    try:
        inspector = inspect(db.get_bind())
        if not inspector.has_table(table_name):
            return None
        available_cols = {col["name"] for col in inspector.get_columns(table_name)}
    except Exception:
        return None

    selected_cols = [c for c in desired_columns if c in available_cols]
    if not selected_cols or "id" not in available_cols or "user_id" not in available_cols:
        return None

    cols_sql = ", ".join(selected_cols)

    if row_id is not None:
        row = (
            db.execute(
                text(
                    f"SELECT {cols_sql} FROM {table_name} "
                    "WHERE id = :row_id AND user_id = :user_id LIMIT 1"
                ),
                {"row_id": row_id, "user_id": user_id},
            )
            .mappings()
            .first()
        )
        if row is not None:
            return dict(row)

    if assessment_col in available_cols:
        row = (
            db.execute(
                text(
                    f"SELECT {cols_sql} FROM {table_name} "
                    f"WHERE {assessment_col} = :assessment_id AND user_id = :user_id "
                    "ORDER BY id DESC LIMIT 1"
                ),
                {"assessment_id": assessment_id, "user_id": user_id},
            )
            .mappings()
            .first()
        )
        if row is not None:
            return dict(row)

    return None


def adapt_patient_profile(
    db: Session,
    user: User,
    latest_symptom: Optional[PatientSymptom] = None,
) -> PatientProfileSummary:
    """Builds permitted patient profile summary from PatientProfile + User."""
    profile = (
        db.query(PatientProfile)
        .filter(PatientProfile.user_id == user.id)
        .first()
    )

    age = profile.age if profile and profile.age is not None else (
        latest_symptom.age if latest_symptom else None
    )
    gender = (profile.gender if profile and profile.gender else None) or (
        latest_symptom.gender if latest_symptom and latest_symptom.gender else None
    )

    return PatientProfileSummary(
        user_id=user.id,
        full_name=profile.full_name if profile and profile.full_name else user.full_name,
        email=profile.email if profile and profile.email else user.email,
        age=age,
        gender=gender,
        blood_group=profile.blood_group if profile else None,
        contact_number=profile.contact_number if profile else None,
        emergency_contact=profile.emergency_contact if profile else None,
    )


def sanitize_prediction_snapshot(
    raw_prediction: Optional[Dict[str, Any]],
) -> Optional[str]:
    """
    Sanitizes an incoming Module 3 HTTP prediction payload for historical preservation.
    Returns JSON string or None if nothing meaningful was supplied.
    """
    if not raw_prediction or not isinstance(raw_prediction, dict):
        return None

    inner = (
        raw_prediction.get("prediction_result")
        if isinstance(raw_prediction.get("prediction_result"), dict)
        else raw_prediction
    )
    if not isinstance(inner, dict):
        return None

    primary = (
        inner.get("prediction")
        or inner.get("predicted_disease")
        or inner.get("primary_prediction")
    )
    top_raw = inner.get("top_predictions")
    top_clean: List[Dict[str, Any]] = []

    if isinstance(top_raw, list):
        for item in top_raw[:3]:
            if not isinstance(item, dict) or not item.get("disease"):
                continue
            top_clean.append(
                {
                    "disease": str(item.get("disease")),
                    "probability_percent": (
                        str(item["probability_percent"])
                        if item.get("probability_percent") is not None
                        else None
                    ),
                    "confidence_tier": (
                        str(item["confidence_tier"])
                        if item.get("confidence_tier") is not None
                        else None
                    ),
                    "category": (
                        str(item["category"])
                        if item.get("category") is not None
                        else None
                    ),
                    "clinical_reason": (
                        str(item["clinical_reason"])
                        if item.get("clinical_reason") is not None
                        else None
                    ),
                    "matched_symptoms": [
                        str(s) for s in (item.get("matched_symptoms") or [])
                    ],
                }
            )

    if not primary and not top_clean:
        return None

    snapshot = {
        "primary_prediction": str(primary) if primary else top_clean[0]["disease"],
        "confidence_tier": str(
            inner.get("confidence")
            or (top_clean[0].get("confidence_tier") if top_clean else None)
            or "Experimental Model Score"
        ),
        "category": str(
            inner.get("category")
            or (top_clean[0].get("category") if top_clean else None)
            or "Not available"
        ),
        "top_predictions": top_clean,
        "notice": str(
            raw_prediction.get("notice")
            or inner.get("notice")
            or "Preliminary model output only; not a confirmed medical diagnosis."
        ),
    }
    return json.dumps(snapshot)


def adapt_prediction_snapshot(raw_json: Optional[str]) -> DiseasePredictionSummary:
    """Parses a stored Module 3 prediction snapshot without inventing values."""
    if not raw_json:
        return DiseasePredictionSummary(available=False)

    try:
        data = json.loads(raw_json)
        if not isinstance(data, dict):
            return DiseasePredictionSummary(available=False)
    except (json.JSONDecodeError, TypeError):
        return DiseasePredictionSummary(available=False)

    top_items: List[PredictionMatchItem] = []
    for item in data.get("top_predictions") or []:
        if isinstance(item, dict) and item.get("disease"):
            top_items.append(PredictionMatchItem(**item))

    primary = data.get("primary_prediction")
    if not primary and not top_items:
        return DiseasePredictionSummary(available=False)

    return DiseasePredictionSummary(
        available=True,
        primary_prediction=str(primary or "Not available"),
        confidence_tier=str(data.get("confidence_tier") or "Not available"),
        category=str(data.get("category") or "Not available"),
        top_predictions=top_items,
        notice=data.get("notice"),
    )


def adapt_disease_prediction(
    db: Session,
    user_id: int,
    assessment_id: int,
    disease_prediction_id: Optional[int] = None,
    prediction_snapshot_json: Optional[str] = None,
) -> tuple[DiseasePredictionSummary, Optional[int]]:
    """
    Retrieves persisted Module 3 DiseasePrediction records linked to an assessment,
    falling back to an explicitly stored prediction snapshot if present.
    Returns (summary, resolved_disease_prediction_id).
    """
    pred_row = None
    if disease_prediction_id is not None:
        pred_row = (
            db.query(DiseasePrediction)
            .filter(
                DiseasePrediction.id == disease_prediction_id,
                DiseasePrediction.user_id == user_id,
            )
            .first()
        )
    if pred_row is None:
        pred_row = (
            db.query(DiseasePrediction)
            .filter(
                DiseasePrediction.patient_symptom_id == assessment_id,
                DiseasePrediction.user_id == user_id,
            )
            .order_by(DiseasePrediction.id.desc())
            .first()
        )

    if pred_row is not None:
        normalized_json: Optional[str] = None
        if pred_row.prediction_payload_json:
            try:
                parsed_payload = json.loads(pred_row.prediction_payload_json)
                normalized_json = sanitize_prediction_snapshot(parsed_payload)
            except (json.JSONDecodeError, TypeError):
                normalized_json = None
        if normalized_json is not None:
            return adapt_prediction_snapshot(normalized_json), pred_row.id

        top_items: List[PredictionMatchItem] = []
        try:
            raw_top = json.loads(pred_row.top_predictions_json or "[]")
            if isinstance(raw_top, list):
                for item in raw_top[:3]:
                    if isinstance(item, dict) and item.get("disease"):
                        top_items.append(
                            PredictionMatchItem(
                                disease=str(item.get("disease")),
                                probability_percent=(
                                    str(item["probability_percent"])
                                    if item.get("probability_percent") is not None
                                    else None
                                ),
                                confidence_tier=(
                                    str(item["confidence_tier"])
                                    if item.get("confidence_tier") is not None
                                    else None
                                ),
                                category=(
                                    str(item["category"])
                                    if item.get("category") is not None
                                    else None
                                ),
                                clinical_reason=(
                                    str(item["clinical_reason"])
                                    if item.get("clinical_reason") is not None
                                    else None
                                ),
                                matched_symptoms=[
                                    str(s) for s in (item.get("matched_symptoms") or [])
                                ],
                            )
                        )
        except (json.JSONDecodeError, TypeError):
            pass

        return (
            DiseasePredictionSummary(
                available=True,
                primary_prediction=pred_row.predicted_disease,
                confidence_tier=pred_row.confidence_tier or "Not available",
                category=pred_row.category or "Not available",
                top_predictions=top_items,
                notice=pred_row.notice,
            ),
            pred_row.id,
        )

    return adapt_prediction_snapshot(prediction_snapshot_json), None


def adapt_risk_assessment(
    db: Session,
    user_id: int,
    assessment_id: int,
    risk_assessment_id: Optional[int] = None,
    emergency_assessment_id: Optional[int] = None,
) -> tuple[RiskAssessmentSummary, Optional[int], Optional[int]]:
    """
    Safely retrieves Module 4 RiskAssessment and EmergencyAssessment records when
    those optional upstream tables exist in the active DB.
    """
    risk_row = _fetch_optional_upstream_row(
        db,
        "risk_assessments",
        ["id", "severity_level", "risk_score", "risk_category", "emergency_flag", "assessment_details"],
        user_id=user_id,
        assessment_col="patient_symptom_id",
        assessment_id=assessment_id,
        row_id=risk_assessment_id,
    )
    emg_row = _fetch_optional_upstream_row(
        db,
        "emergency_assessments",
        ["id", "emergency_detected", "emergency_level", "matched_symptoms", "message"],
        user_id=user_id,
        assessment_col="patient_symptom_id",
        assessment_id=assessment_id,
        row_id=emergency_assessment_id,
    )

    if risk_row is None and emg_row is None:
        return RiskAssessmentSummary(available=False), None, None

    matched_symptoms: List[str] = []
    emergency_level = "Not available"
    emergency_message: Optional[str] = None
    assessment_notice: Optional[str] = None

    if risk_row is not None and risk_row.get("assessment_details"):
        try:
            details = json.loads(risk_row["assessment_details"])
            sev = details.get("severity_assessment") or {}
            emg = details.get("emergency_assessment") or {}
            matched_symptoms = [str(s) for s in (emg.get("matched_symptoms") or [])]
            if emg.get("emergency_level"):
                emergency_level = str(emg["emergency_level"])
            emergency_message = emg.get("message")
            assessment_notice = sev.get("assessment_notice")
        except (json.JSONDecodeError, TypeError):
            pass

    if emg_row is not None:
        if not matched_symptoms:
            matched_symptoms = parse_json_list(emg_row.get("matched_symptoms"))
        if emg_row.get("emergency_level"):
            emergency_level = str(emg_row["emergency_level"])
        if not emergency_message:
            emergency_message = emg_row.get("message")

    emergency_detected = (
        bool(risk_row["emergency_flag"])
        if risk_row is not None and risk_row.get("emergency_flag") is not None
        else (
            bool(emg_row["emergency_detected"])
            if emg_row is not None and emg_row.get("emergency_detected") is not None
            else None
        )
    )

    summary = RiskAssessmentSummary(
        available=True,
        risk_assessment_id=risk_row["id"] if risk_row else None,
        severity_level=(
            str(risk_row["severity_level"])
            if risk_row and risk_row.get("severity_level")
            else "Not available"
        ),
        risk_score=risk_row.get("risk_score") if risk_row else None,
        risk_category=(
            str(risk_row["risk_category"])
            if risk_row and risk_row.get("risk_category")
            else "Not available"
        ),
        emergency_detected=emergency_detected,
        emergency_level=emergency_level,
        matched_emergency_symptoms=matched_symptoms,
        emergency_message=emergency_message,
        assessment_notice=assessment_notice,
    )

    return (
        summary,
        risk_row["id"] if risk_row else None,
        emg_row["id"] if emg_row else None,
    )


def adapt_recommendations(
    db: Session,
    user_id: int,
    assessment_id: int,
    preventive_care_id: Optional[int] = None,
) -> tuple[RecommendationsSummary, Optional[int]]:
    """Safely retrieves persisted Module 5 Preventive Care records when table exists."""
    rec_row = _fetch_optional_upstream_row(
        db,
        "preventive_care_assessments",
        ["id", "identified_concerns", "prediction_status", "suggestions_json", "status_message"],
        user_id=user_id,
        assessment_col="assessment_id",
        assessment_id=assessment_id,
        row_id=preventive_care_id,
    )

    if rec_row is None:
        return RecommendationsSummary(available=False), None

    suggestions: List[RecommendationItemSummary] = []
    try:
        parsed = json.loads(rec_row.get("suggestions_json") or "[]")
        if isinstance(parsed, list):
            for item in parsed:
                if isinstance(item, dict) and item.get("recommendation_text"):
                    suggestions.append(
                        RecommendationItemSummary(
                            recommendation_id=item.get("recommendation_id"),
                            condition_name=str(item.get("condition_name") or "General"),
                            recommendation_type=str(
                                item.get("recommendation_type") or "preventive_care"
                            ),
                            recommendation_text=str(item["recommendation_text"]),
                            relevance_reason=item.get("relevance_reason"),
                            source=str(item.get("source") or "Not specified"),
                        )
                    )
    except (json.JSONDecodeError, TypeError):
        pass

    return (
        RecommendationsSummary(
            available=True,
            preventive_care_id=rec_row["id"],
            status=str(rec_row.get("prediction_status") or "Not available"),
            identified_concerns=parse_json_list(rec_row.get("identified_concerns")),
            suggestions=suggestions,
            status_message=rec_row.get("status_message"),
        ),
        rec_row["id"],
    )


def adapt_lifestyle_advice(
    db: Session,
    user_id: int,
    assessment_id: int,
    lifestyle_advice_id: Optional[int] = None,
) -> tuple[Optional[LifestyleAdviceSummary], Optional[int]]:
    """Optionally reads persisted Lifestyle Advice if that table exists in DB."""
    row = _fetch_optional_upstream_row(
        db,
        "lifestyle_advice_assessments",
        ["id", "activity_mode", "high_caution", "risk_category_received", "advice_json"],
        user_id=user_id,
        assessment_col="assessment_id",
        assessment_id=assessment_id,
        row_id=lifestyle_advice_id,
    )
    if row is None:
        return None, None

    try:
        parsed = json.loads(row.get("advice_json") or "{}")
    except (json.JSONDecodeError, TypeError):
        parsed = {}
    meta = parsed.get("metadata") or {}
    return (
        LifestyleAdviceSummary(
            available=True,
            lifestyle_advice_id=row["id"],
            activity_mode=str(row.get("activity_mode") or meta.get("activity_mode") or "Not available"),
            high_caution=bool(row.get("high_caution")),
            risk_category_received=str(row.get("risk_category_received") or "unknown"),
            categories=parsed.get("categories") or {},
            safety_notice=parsed.get("safety_notice"),
            limitations=parsed.get("limitations"),
            validation_status=meta.get("validation_status"),
        ),
        row["id"],
    )


def adapt_healthcare_recommendations(
    db: Session,
    user_id: int,
    assessment_id: int,
    healthcare_recommendation_id: Optional[int] = None,
) -> tuple[Optional[HealthcareRecommendationsSummary], Optional[int]]:
    """Optionally reads persisted Healthcare Recommendations if that table exists in DB."""
    row = _fetch_optional_upstream_row(
        db,
        "healthcare_recommendations_assessments",
        ["id", "emergency_priority", "clinical_specification_status", "recommendations_json"],
        user_id=user_id,
        assessment_col="assessment_id",
        assessment_id=assessment_id,
        row_id=healthcare_recommendation_id,
    )
    if row is None:
        return None, None

    try:
        parsed = json.loads(row.get("recommendations_json") or "{}")
    except (json.JSONDecodeError, TypeError):
        parsed = {}
    return (
        HealthcareRecommendationsSummary(
            available=True,
            healthcare_recommendation_id=row["id"],
            emergency_priority=bool(row.get("emergency_priority")),
            clinical_specification_status=str(row.get("clinical_specification_status") or "Not available"),
            general_care_guidance=parsed.get("general_care_guidance") or [],
            medical_disclaimer=parsed.get("medical_disclaimer"),
        ),
        row["id"],
    )


def adapt_follow_up_guidance(
    db: Session,
    user_id: int,
    assessment_id: int,
    follow_up_guidance_id: Optional[int] = None,
) -> tuple[Optional[FollowUpGuidanceSummary], Optional[int]]:
    """Optionally reads persisted Follow-up Guidance if that table exists in DB."""
    row = _fetch_optional_upstream_row(
        db,
        "follow_up_guidance_assessments",
        ["id", "emergency_priority", "follow_up_interval", "urgency_classification", "clinician_approved", "guidance_json"],
        user_id=user_id,
        assessment_col="assessment_id",
        assessment_id=assessment_id,
        row_id=follow_up_guidance_id,
    )
    if row is None:
        return None, None

    try:
        parsed = json.loads(row.get("guidance_json") or "{}")
    except (json.JSONDecodeError, TypeError):
        parsed = {}
    return (
        FollowUpGuidanceSummary(
            available=True,
            follow_up_guidance_id=row["id"],
            emergency_priority=bool(row.get("emergency_priority")),
            follow_up_interval=str(row.get("follow_up_interval") or "Not available"),
            urgency_classification=str(row.get("urgency_classification") or "Not available"),
            clinician_approved=bool(row.get("clinician_approved")),
            validation_status=parsed.get("validation_status"),
            guidance_points=parsed.get("guidance_points") or [],
            medical_disclaimer=parsed.get("medical_disclaimer"),
        ),
        row["id"],
    )
