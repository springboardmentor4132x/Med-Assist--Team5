"""Follow-up guidance service for Module 5 Member 4.

Educational prototype only. The rules are not clinically validated.
"""

from datetime import datetime, timezone
from typing import Any, Dict

from module5.follow_up_guidance.backend.schemas.follow_up_schema import (
    FollowUpGuidanceResponse,
)


DISCLAIMER = (
    "Follow-up guidance is educational only, is not a diagnosis, "
    "and is not clinically validated. Consult a qualified healthcare professional."
)


EMERGENCY_WARNING = (
    "Potential emergency indicators were identified. Do not delay seeking "
    "urgent professional medical help. This prototype cannot reliably assess "
    "emergencies."
)


UNCERTAIN_MARKERS = {
    "",
    "unknown",
    "negative",
    "other",
    "uncertain",
    "not detected",
    "no prediction",
}


def _get_value(data: Any, key: str, default=None):
    """Read values from either dictionaries or Pydantic objects."""
    if isinstance(data, dict):
        return data.get(key, default)

    return getattr(data, key, default)


def _is_uncertain(data: Any) -> bool:
    """Determine whether the prediction should be treated as uncertain."""
    prediction = _get_value(data, "predicted_disease", "")
    outcome = _get_value(data, "prediction_outcome", "")
    confidence = _get_value(data, "confidence_tier", "")

    prediction_text = str(prediction or "").strip().lower()
    outcome_text = str(outcome or "").strip().lower()
    confidence_text = str(confidence or "").strip().lower()

    if prediction_text in UNCERTAIN_MARKERS:
        return True

    if outcome_text in UNCERTAIN_MARKERS:
        return True

    if any(marker in confidence_text for marker in (
        "low", "uncertain", "unknown", "experimental", "unvalidated"
    )):
        return True

    return False


def _emergency_detected(data: Any) -> bool:
    """Check explicit emergency indicators from upstream assessment."""
    explicit_flag = bool(_get_value(data, "emergency_detected", False))

    emergency_level = str(
        _get_value(data, "emergency_level", "") or ""
    ).strip().lower()

    emergency_levels = {
        "urgent",
        "critical",
        "emergency",
        "high",
    }

    return explicit_flag or emergency_level in emergency_levels


def _build_item(
    category: str,
    recommendation: str,
    timeframe: str,
    reason: str,
) -> Dict[str, str]:
    """Build a recommendation item."""
    return {
        "category": category,
        "recommendation": recommendation,
        "timeframe": timeframe,
        "reason": reason,
    }


def generate_follow_up_guidance(assessment: Any) -> Dict[str, Any]:
    """Generate cautious follow-up guidance from assessment information."""

    assessment_id = _get_value(assessment, "assessment_id")
    predicted_disease = _get_value(assessment, "predicted_disease")
    severity = str(
        _get_value(assessment, "severity_level", "") or ""
    ).strip().lower()
    duration = _get_value(assessment, "duration_days")

    uncertain = _is_uncertain(assessment)
    emergency = _emergency_detected(assessment)

    recommendations = []
    status = "routine_follow_up"
    follow_up_required = True
    follow_up_timeframe = "Monitor symptoms and arrange follow-up as appropriate."

    # Emergency priority overrides routine follow-up suggestions.
    if emergency:
        status = "emergency_priority"
        follow_up_timeframe = "Seek urgent professional medical help now."
        recommendations.append(
            _build_item(
                "emergency",
                "Seek urgent professional medical assessment. Do not rely on "
                "this prototype to determine emergency care.",
                "Immediately",
                "An emergency indicator was supplied by the assessment.",
            )
        )

    else:
        if severity in {"severe", "high", "critical"}:
            follow_up_timeframe = (
                "Seek prompt professional medical assessment."
            )
            recommendations.append(
                _build_item(
                    "severity_follow_up",
                    "Arrange prompt evaluation by a qualified healthcare "
                    "professional for concerning or severe symptoms.",
                    "Promptly",
                    "The assessment reported a higher severity level.",
                )
            )

        elif severity in {"moderate", "medium"}:
            follow_up_timeframe = (
                "Arrange a healthcare review if symptoms persist or worsen."
            )
            recommendations.append(
                _build_item(
                    "symptom_review",
                    "Consider arranging a healthcare review, especially if "
                    "symptoms persist, worsen, or interfere with daily life.",
                    "If persistent or worsening",
                    "The assessment reported moderate symptom severity.",
                )
            )

        else:
            recommendations.append(
                _build_item(
                    "symptom_monitoring",
                    "Monitor symptoms and seek professional advice if they "
                    "persist, worsen, or new concerning symptoms develop.",
                    "Ongoing; reassess if symptoms change",
                    "Symptoms may change after the initial assessment.",
                )
            )

        if duration is not None and duration >= 7:
            recommendations.append(
                _build_item(
                    "persistent_symptoms",
                    "Consider a healthcare professional review because symptoms "
                    "have been reported for an extended period.",
                    "Arrange a review",
                    "Reported symptom duration is seven days or longer.",
                )
            )

        if uncertain:
            recommendations.append(
                _build_item(
                    "uncertain_prediction",
                    "Do not treat the predicted condition as confirmed. "
                    "Discuss persistent or concerning symptoms with a "
                    "qualified healthcare professional.",
                    "When seeking healthcare advice",
                    "The prediction or confidence information is uncertain.",
                )
            )

    result = {
        "assessment_id": assessment_id,
        "identified_condition": predicted_disease,
        "status": status,
        "prediction_uncertain": uncertain,
        "follow_up_required": follow_up_required,
        "follow_up_timeframe": follow_up_timeframe,
        "recommendations": recommendations,
        "emergency_priority": emergency,
        "emergency_warning": EMERGENCY_WARNING if emergency else None,
        "disclaimer": DISCLAIMER,
        "generated_at": datetime.now(timezone.utc),
    }

    # Validate the service output against the response schema.
    validated = FollowUpGuidanceResponse.model_validate(result)

    return validated.model_dump()
