"""
MedAssist AI - Module 5 (Component 2): Preventive Care Suggestions Service.

Handles Knowledge Base seeding/querying (preventive_care only), strict user
isolation on stored assessments, Module 4 emergency priority checking, and
rule-based suggestion selection and persistence.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
from typing import List, Optional, Tuple

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from backend.database.models import (
    EmergencyAssessment,
    PatientSymptom,
    PreventiveCareRecord,
    RecommendationKnowledgeBase,
    User,
)
from module4.emergency_case_identification.backend.services.emergency_identifier import (
    identify_emergency_cases,
)
from module5.preventive_care_suggestions.backend.schemas.preventive_care_schema import (
    PreventiveCareGenerateRequest,
    PreventiveCareResponse,
    PreventiveCareSuggestionItem,
)
from module5.preventive_care_suggestions.backend.services.preventive_care_rules import (
    EMERGENCY_PRIORITY_WARNING,
    INSUFFICIENT_DATA_MESSAGE,
    MEDICAL_DISCLAIMER,
    PREVENTIVE_CARE_SEED_DATA,
    PREVENTIVE_CARE_TYPE,
    resolve_preventive_context,
)


def ensure_knowledge_base_seeded(db: Session) -> None:
    """
    Idempotently inserts verified preventive care seed rules into PostgreSQL.
    Never modifies existing rows (preserving any is_active=False overrides).
    """
    existing_keys = {
        (row.condition_name, row.recommendation_type, row.recommendation_text)
        for row in db.query(
            RecommendationKnowledgeBase.condition_name,
            RecommendationKnowledgeBase.recommendation_type,
            RecommendationKnowledgeBase.recommendation_text,
        ).all()
    }

    to_insert: List[RecommendationKnowledgeBase] = []
    for seed in PREVENTIVE_CARE_SEED_DATA:
        key = (seed.condition_name, seed.recommendation_type, seed.recommendation_text)
        if key not in existing_keys:
            existing_keys.add(key)
            to_insert.append(
                RecommendationKnowledgeBase(
                    condition_name=seed.condition_name,
                    recommendation_type=seed.recommendation_type,
                    recommendation_text=seed.recommendation_text,
                    relevance_reason=seed.relevance_reason,
                    source=seed.source,
                    is_active=seed.is_active,
                )
            )

    if to_insert:
        db.add_all(to_insert)
        db.commit()


def get_active_knowledge_base_entries(
    db: Session,
    condition_name: Optional[str] = None,
) -> List[RecommendationKnowledgeBase]:
    """Returns active preventive_care entries from RecommendationKnowledgeBase."""
    ensure_knowledge_base_seeded(db)
    query = db.query(RecommendationKnowledgeBase).filter(
        RecommendationKnowledgeBase.recommendation_type == PREVENTIVE_CARE_TYPE,
        RecommendationKnowledgeBase.is_active.is_(True),
    )
    if condition_name:
        query = query.filter(
            RecommendationKnowledgeBase.condition_name == condition_name
        )
    return query.order_by(RecommendationKnowledgeBase.recommendation_id.asc()).all()


def _parse_json_list(raw_value: Optional[str]) -> List[str]:
    if not raw_value:
        return []
    try:
        parsed = json.loads(raw_value)
        if isinstance(parsed, list):
            return [str(item) for item in parsed if str(item).strip()]
    except (json.JSONDecodeError, TypeError):
        pass
    return []


def _get_authorized_assessment(
    db: Session,
    assessment_id: int,
    user_id: int,
) -> PatientSymptom:
    """Fetches a PatientSymptom assessment and enforces user ownership."""
    record = (
        db.query(PatientSymptom)
        .filter(PatientSymptom.id == assessment_id)
        .first()
    )
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Assessment #{assessment_id} was not found.",
        )
    if record.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to access another user's assessment.",
        )
    return record


def _check_emergency_priority(
    db: Session,
    *,
    assessment_id: Optional[int],
    user_id: int,
    symptoms: List[str],
    payload: PreventiveCareGenerateRequest,
) -> Tuple[bool, List[str]]:
    """
    Checks Module 4 emergency flags from request payload, linked EmergencyAssessment
    database record, and Module 4 rule screening on submitted symptoms.
    """
    matched_symptoms: List[str] = list(payload.matched_emergency_symptoms or [])
    emergency_detected = bool(
        payload.emergency_detected
        or (payload.emergency_level or "").strip().upper() == "URGENT"
    )

    if assessment_id is not None:
        linked_emergency = (
            db.query(EmergencyAssessment)
            .filter(
                EmergencyAssessment.patient_symptom_id == assessment_id,
                EmergencyAssessment.user_id == user_id,
            )
            .order_by(EmergencyAssessment.id.desc())
            .first()
        )
        if linked_emergency and linked_emergency.emergency_detected:
            emergency_detected = True
            for sym in _parse_json_list(linked_emergency.matched_symptoms):
                if sym not in matched_symptoms:
                    matched_symptoms.append(sym)

    if symptoms:
        try:
            screened = identify_emergency_cases(symptoms)
            if screened.get("emergency_detected"):
                emergency_detected = True
                for sym in screened.get("matched_symptoms", []):
                    if sym not in matched_symptoms:
                        matched_symptoms.append(sym)
        except ValueError:
            pass

    return emergency_detected, matched_symptoms


def _select_active_suggestions(
    db: Session,
    concerns: List[str],
) -> List[PreventiveCareSuggestionItem]:
    """Retrieves deduplicated active preventive care suggestions for identified concerns."""
    if not concerns:
        return []

    rows = (
        db.query(RecommendationKnowledgeBase)
        .filter(
            RecommendationKnowledgeBase.recommendation_type == PREVENTIVE_CARE_TYPE,
            RecommendationKnowledgeBase.is_active.is_(True),
            RecommendationKnowledgeBase.condition_name.in_(concerns),
        )
        .order_by(RecommendationKnowledgeBase.recommendation_id.asc())
        .all()
    )

    rows_by_concern: dict[str, List[RecommendationKnowledgeBase]] = {}
    for row in rows:
        rows_by_concern.setdefault(row.condition_name, []).append(row)

    selected: List[PreventiveCareSuggestionItem] = []
    seen_texts = set()

    for concern in concerns:
        for row in rows_by_concern.get(concern, []):
            normalized_text = row.recommendation_text.strip().lower()
            if normalized_text in seen_texts:
                continue
            seen_texts.add(normalized_text)
            selected.append(
                PreventiveCareSuggestionItem(
                    recommendation_id=row.recommendation_id,
                    condition_name=row.condition_name,
                    recommendation_type=row.recommendation_type,
                    recommendation_text=row.recommendation_text,
                    relevance_reason=row.relevance_reason,
                    source=row.source,
                )
            )

    return selected


def generate_preventive_care(
    db: Session,
    user: User,
    payload: PreventiveCareGenerateRequest,
) -> PreventiveCareResponse:
    """
    Evaluates available assessment data, enforces Module 4 emergency priority,
    selects active preventive_care KB rules, and persists the user-scoped record.
    """
    ensure_knowledge_base_seeded(db)

    assessment_record: Optional[PatientSymptom] = None
    if payload.assessment_id is not None:
        assessment_record = _get_authorized_assessment(
            db, payload.assessment_id, user.id
        )

    # Combine stored assessment data with any explicit Module 3 / 4 request context
    symptoms = list(payload.symptoms or [])
    if not symptoms and assessment_record is not None:
        symptoms = _parse_json_list(assessment_record.symptoms)

    blood_pressure = payload.blood_pressure or (
        assessment_record.blood_pressure if assessment_record else None
    )
    cholesterol_level = payload.cholesterol_level or (
        assessment_record.cholesterol_level if assessment_record else None
    )
    age = payload.age if payload.age is not None else (
        assessment_record.age if assessment_record else None
    )

    has_any_signal = any(
        [
            assessment_record is not None,
            bool(symptoms),
            bool((payload.predicted_disease or "").strip()),
            bool((payload.prediction_outcome or "").strip()),
            bool(payload.top_predictions),
            bool((blood_pressure or "").strip()),
            bool((cholesterol_level or "").strip()),
            age is not None,
        ]
    )

    generated_at = datetime.now(timezone.utc)

    if not has_any_signal:
        return PreventiveCareResponse(
            record_id=None,
            assessment_id=None,
            status="insufficient_information",
            identified_concerns=[],
            unmapped_conditions=[],
            prediction_uncertain=False,
            uncertainty_notice=None,
            emergency_priority=False,
            emergency_warning=None,
            matched_emergency_symptoms=[],
            suggestions=[],
            message=INSUFFICIENT_DATA_MESSAGE,
            medical_disclaimer=MEDICAL_DISCLAIMER,
            generated_at=generated_at,
        )

    # Safety Priority: Module 4 Emergency Check takes precedence over preventive suggestions
    emergency_detected, matched_emergency_symptoms = _check_emergency_priority(
        db,
        assessment_id=payload.assessment_id,
        user_id=user.id,
        symptoms=symptoms,
        payload=payload,
    )
    concerns, unmapped_conditions, prediction_uncertain, uncertainty_notice = (
        resolve_preventive_context(
            predicted_disease=payload.predicted_disease,
            prediction_outcome=payload.prediction_outcome,
            confidence_tier=payload.confidence_tier,
            top_predictions=payload.top_predictions,
            symptoms=symptoms,
            blood_pressure=blood_pressure,
            cholesterol_level=cholesterol_level,
            age=age,
        )
    )
    if emergency_detected:
        record = PreventiveCareRecord(
            user_id=user.id,
            assessment_id=payload.assessment_id,
            identified_concerns=json.dumps([]),
            prediction_status="emergency_priority",
            emergency_detected=True,
            suggestions_json=json.dumps([]),
            status_message=EMERGENCY_PRIORITY_WARNING,
            created_at=generated_at,
        )
        db.add(record)
        db.commit()
        db.refresh(record)

        return PreventiveCareResponse(
            record_id=record.id,
            assessment_id=payload.assessment_id,
            status="emergency_priority",
            identified_concerns=[],
            unmapped_conditions=[],
            prediction_uncertain=prediction_uncertain,
            uncertainty_notice=uncertainty_notice,
            emergency_priority=True,
            emergency_warning=EMERGENCY_PRIORITY_WARNING,
            matched_emergency_symptoms=matched_emergency_symptoms,
            suggestions=[],
            message=EMERGENCY_PRIORITY_WARNING,
            medical_disclaimer=MEDICAL_DISCLAIMER,
            generated_at=record.created_at,
        )



    suggestions = _select_active_suggestions(db, concerns)

    if suggestions:
        if unmapped_conditions:
            status_code = "partial_mapped"
            message = (
                f"Generated {len(suggestions)} preventive care suggestion(s) for "
                f"{', '.join(concerns)}. No verified preventive care rule is mapped for: "
                f"{', '.join(unmapped_conditions)}."
            )
        else:
            status_code = "uncertain" if prediction_uncertain else "generated"
            message = (
                f"Generated {len(suggestions)} preventive care suggestion(s) based on "
                f"identified health concern(s): {', '.join(concerns)}."
            )
    elif unmapped_conditions:
        status_code = "unmapped_condition"
        message = (
            f"No verified preventive care rule is currently mapped in the knowledge base for: "
            f"{', '.join(unmapped_conditions)}. Please consult a qualified healthcare professional."
        )
    else:
        status_code = "insufficient_information"
        message = INSUFFICIENT_DATA_MESSAGE

    record = PreventiveCareRecord(
        user_id=user.id,
        assessment_id=payload.assessment_id,
        identified_concerns=json.dumps(concerns),
        prediction_status=status_code,
        emergency_detected=False,
        suggestions_json=json.dumps([s.model_dump() for s in suggestions]),
        status_message=message,
        created_at=generated_at,
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    return PreventiveCareResponse(
        record_id=record.id,
        assessment_id=payload.assessment_id,
        status=status_code,
        identified_concerns=concerns,
        unmapped_conditions=unmapped_conditions,
        prediction_uncertain=prediction_uncertain,
        uncertainty_notice=uncertainty_notice,
        emergency_priority=False,
        emergency_warning=None,
        matched_emergency_symptoms=[],
        suggestions=suggestions,
        message=message,
        medical_disclaimer=MEDICAL_DISCLAIMER,
        generated_at=record.created_at,
    )


def get_preventive_care_for_assessment(
    db: Session,
    user: User,
    assessment_id: int,
) -> PreventiveCareResponse:
    """Retrieves stored Preventive Care Suggestions for an authorized assessment_id."""
    _get_authorized_assessment(db, assessment_id, user.id)

    record = (
        db.query(PreventiveCareRecord)
        .filter(
            PreventiveCareRecord.assessment_id == assessment_id,
            PreventiveCareRecord.user_id == user.id,
        )
        .order_by(PreventiveCareRecord.id.desc())
        .first()
    )

    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No preventive care suggestions have been generated for assessment #{assessment_id}.",
        )

    raw_suggestions = []
    try:
        parsed = json.loads(record.suggestions_json)
        if isinstance(parsed, list):
            raw_suggestions = [PreventiveCareSuggestionItem(**item) for item in parsed]
    except (json.JSONDecodeError, TypeError):
        raw_suggestions = []

    return PreventiveCareResponse(
        record_id=record.id,
        assessment_id=record.assessment_id,
        status=record.prediction_status,
        identified_concerns=_parse_json_list(record.identified_concerns),
        unmapped_conditions=[],
        prediction_uncertain=(record.prediction_status == "uncertain"),
        uncertainty_notice=(
            "Module 3 prediction output is an experimental, unvalidated screening "
            "signal rather than a confirmed diagnosis. Discuss these results with "
            "a qualified healthcare professional."
            if record.prediction_status == "uncertain"
            else None
        ),
        emergency_priority=bool(record.emergency_detected),
        emergency_warning=(
            EMERGENCY_PRIORITY_WARNING if record.emergency_detected else None
        ),
        matched_emergency_symptoms=[],
        suggestions=raw_suggestions,
        message=record.status_message,
        medical_disclaimer=MEDICAL_DISCLAIMER,
        generated_at=record.created_at,
    )
