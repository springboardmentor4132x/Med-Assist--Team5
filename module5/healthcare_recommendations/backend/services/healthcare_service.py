
"""
Module 5 - Member 1: Healthcare Recommendation service.

Standalone educational recommendation service.
No diagnosis, prescription, or clinically validated decision-making.
"""

from datetime import datetime, timezone
import re
from typing import Any, Dict, Optional

from module5.healthcare_recommendations.backend.services.healthcare_rules import (
    CONDITION_ALIASES,
    EMERGENCY_SYMPTOM_MARKERS,
    GENERAL_HEALTHCARE_RULES,
    HEALTHCARE_RULES,
    MEDICAL_DISCLAIMER,
    UNCERTAIN_PREDICTION_MARKERS,
)


EMERGENCY_LEVELS = {"urgent", "critical", "emergency", "high"}


def _get_value(data: Any, key: str, default=None):
    """Read a field from either a dictionary or a Pydantic object."""
    if isinstance(data, dict):
        return data.get(key, default)
    return getattr(data, key, default)


def _normalize_condition(raw_condition: Optional[str]) -> Optional[str]:
    """Resolve a prediction name to a supported healthcare condition."""
    if not isinstance(raw_condition, str):
        return None

    normalized = raw_condition.strip().lower()
    if not normalized or normalized in UNCERTAIN_PREDICTION_MARKERS:
        return None

    return CONDITION_ALIASES.get(normalized)


def _is_uncertain(data: Any, raw_condition: Optional[str]) -> bool:
    """Identify generic, binary, low-confidence, or competing predictions."""

    condition_key = (raw_condition or "").strip().lower()

    outcome = str(
        _get_value(data, "prediction_outcome", "") or ""
    ).strip().lower()

    confidence = str(
        _get_value(data, "confidence_tier", "") or ""
    ).strip().lower()

    top_predictions = _get_value(data, "top_predictions", None) or []

    if condition_key in UNCERTAIN_PREDICTION_MARKERS:
        return True

    if outcome in {"positive", "negative", "unknown", "uncertain"}:
        return True

    if any(
        token in confidence
        for token in ("low", "uncertain", "experimental", "unvalidated")
    ):
        return True

    # Multiple competing predictions must not be treated as a confirmed diagnosis.
    if isinstance(top_predictions, (list, tuple)) and len(top_predictions) > 1:
        return True

    return False


def _find_emergency_symptoms(data: Any) -> list[str]:
    """Find emergency indicators while ignoring common symptom negations."""
    symptoms = _get_value(data, "symptoms", None) or []
    matched = _get_value(data, "matched_emergency_symptoms", None) or []

    combined = []
    for item in list(symptoms) + list(matched):
        if isinstance(item, str) and item.strip():
            combined.append(item.strip().lower())

    negation_pattern = re.compile(
        r"\b(?:no|not|denies|deny|denied|without|negative for|absence of)"
        r"(?:\s+\w+){0,3}\s*$"
    )

    found = []
    for symptom in combined:
        for marker in EMERGENCY_SYMPTOM_MARKERS:
            marker_pattern = re.compile(r"\b" + re.escape(marker) + r"\b")
            match = marker_pattern.search(symptom)
            if not match:
                continue

            prefix = symptom[:match.start()]
            if negation_pattern.search(prefix):
                continue

            if marker not in found:
                found.append(marker)
            break

    return found


def generate_healthcare_recommendations(
    assessment: Any = None,
) -> Dict[str, Any]:
    """
    Generate educational healthcare guidance from prediction and symptom inputs.

    Emergency indicators override routine healthcare recommendations.
    This function does not diagnose or prescribe.
    """
    data = assessment or {}

    assessment_id = _get_value(data, "assessment_id", None)
    raw_condition = _get_value(data, "predicted_disease", None)

    if not isinstance(raw_condition, str):
        raw_condition = ""

    condition = _normalize_condition(raw_condition)
    uncertain = _is_uncertain(data, raw_condition)

    emergency_detected = bool(
        _get_value(data, "emergency_detected", False)
    )

    emergency_level = str(
        _get_value(data, "emergency_level", "") or ""
    ).strip().lower()

    matched_emergency_symptoms = _find_emergency_symptoms(data)

    emergency_priority = (
        emergency_detected
        or emergency_level in EMERGENCY_LEVELS
        or bool(matched_emergency_symptoms)
    )

    generated_at = datetime.now(timezone.utc)

    if emergency_priority:
        warning = (
            "Emergency indicators were reported. Seek immediate emergency medical "
            "assistance through your local emergency service. Do not rely on this "
            "recommendation system for emergency care."
        )

        return {
            "assessment_id": assessment_id,
            "status": "emergency_priority",
            "identified_condition": condition,
            "prediction_uncertain": uncertain,
            "uncertainty_notice": (
                "The disease prediction is uncertain and must not be treated as "
                "a confirmed diagnosis."
                if uncertain else None
            ),
            "emergency_priority": True,
            "emergency_warning": warning,
            "matched_emergency_symptoms": matched_emergency_symptoms,
            "recommendations": [],
            "message": (
                "Routine healthcare recommendations were suppressed "
                "due to emergency priority."
            ),
            "medical_disclaimer": MEDICAL_DISCLAIMER,
            "generated_at": generated_at,
        }

    if condition:
        selected_rules = HEALTHCARE_RULES.get(condition, [])
        status = "condition_matched"
        message = "Healthcare guidance generated for the mapped prediction."
    else:
        selected_rules = GENERAL_HEALTHCARE_RULES
        status = "general_guidance"
        message = (
            "No supported condition was mapped. "
            "General healthcare guidance is provided."
        )

    recommendations = []

    for rule in selected_rules:
        recommendations.append({
            "condition_name": condition or "General",
            "title": rule["title"],
            "recommendation_text": rule["advice"],
            "relevance_reason": rule["reason"],
            "source": rule["source"],
            "source_url": rule.get("source_url") or None,
        })

    uncertainty_notice = None

    if uncertain or not condition:
        uncertainty_notice = (
            "The prediction is uncertain or unmapped. This output does not confirm "
            "a disease. Use the guidance as general educational information and seek "
            "professional evaluation."
        )

    return {
        "assessment_id": assessment_id,
        "status": status,
        "identified_condition": condition,
        "prediction_uncertain": uncertain or not condition,
        "uncertainty_notice": uncertainty_notice,
        "emergency_priority": False,
        "emergency_warning": None,
        "matched_emergency_symptoms": [],
        "recommendations": recommendations,
        "message": message,
        "medical_disclaimer": MEDICAL_DISCLAIMER,
        "generated_at": generated_at,
    }
