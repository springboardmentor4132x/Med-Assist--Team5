"""Tests for Module 5 Member 4 - Follow-up Guidance."""

import pytest
from pydantic import ValidationError

from module5.follow_up_guidance.backend.schemas.follow_up_schema import (
    FollowUpGuidanceRequest,
    FollowUpGuidanceResponse,
)
from module5.follow_up_guidance.backend.services.follow_up_service import (
    generate_follow_up_guidance,
)


def test_routine_assessment_generates_monitoring_guidance():
    result = generate_follow_up_guidance({
        "predicted_disease": "Asthma",
        "confidence_tier": "High",
        "severity_level": "Mild",
    })

    assert result["status"] == "routine_follow_up"
    assert result["emergency_priority"] is False
    assert result["recommendations"]
    assert result["recommendations"][0]["category"] == "symptom_monitoring"


def test_moderate_severity_generates_review_guidance():
    result = generate_follow_up_guidance({
        "predicted_disease": "Asthma",
        "confidence_tier": "High",
        "severity_level": "Moderate",
    })

    assert result["status"] == "routine_follow_up"
    assert "healthcare review" in result["follow_up_timeframe"].lower()
    assert any(
        item["category"] == "symptom_review"
        for item in result["recommendations"]
    )


@pytest.mark.parametrize("severity", ["Severe", "High", "Critical"])
def test_high_severity_generates_prompt_follow_up(severity):
    result = generate_follow_up_guidance({
        "predicted_disease": "Asthma",
        "confidence_tier": "High",
        "severity_level": severity,
    })

    assert result["follow_up_required"] is True
    assert any(
        item["category"] == "severity_follow_up"
        for item in result["recommendations"]
    )


def test_symptoms_reported_for_seven_days_adds_persistent_symptom_advice():
    result = generate_follow_up_guidance({
        "predicted_disease": "Asthma",
        "confidence_tier": "High",
        "severity_level": "Mild",
        "duration_days": 7,
    })

    assert any(
        item["category"] == "persistent_symptoms"
        for item in result["recommendations"]
    )


def test_short_duration_does_not_add_persistent_symptom_advice():
    result = generate_follow_up_guidance({
        "predicted_disease": "Asthma",
        "confidence_tier": "High",
        "severity_level": "Mild",
        "duration_days": 2,
    })

    assert not any(
        item["category"] == "persistent_symptoms"
        for item in result["recommendations"]
    )


def test_uncertain_prediction_adds_uncertainty_guidance():
    result = generate_follow_up_guidance({
        "predicted_disease": "Unknown",
        "severity_level": "Mild",
    })

    assert result["prediction_uncertain"] is True
    assert any(
        item["category"] == "uncertain_prediction"
        for item in result["recommendations"]
    )


def test_low_confidence_is_marked_uncertain():
    result = generate_follow_up_guidance({
        "predicted_disease": "Asthma",
        "confidence_tier": "Low Confidence",
        "severity_level": "Mild",
    })

    assert result["prediction_uncertain"] is True


def test_emergency_flag_overrides_routine_guidance():
    result = generate_follow_up_guidance({
        "predicted_disease": "Asthma",
        "severity_level": "Severe",
        "duration_days": 10,
        "emergency_detected": True,
    })

    assert result["status"] == "emergency_priority"
    assert result["emergency_priority"] is True
    assert result["emergency_warning"]
    assert result["follow_up_timeframe"] == (
        "Seek urgent professional medical help now."
    )
    assert len(result["recommendations"]) == 1
    assert result["recommendations"][0]["category"] == "emergency"


@pytest.mark.parametrize("level", ["urgent", "critical", "emergency", "high"])
def test_emergency_level_triggers_emergency_priority(level):
    result = generate_follow_up_guidance({
        "predicted_disease": "Asthma",
        "emergency_level": level,
    })

    assert result["emergency_priority"] is True
    assert result["status"] == "emergency_priority"


def test_response_validates_against_response_schema():
    result = generate_follow_up_guidance({
        "assessment_id": 25,
        "predicted_disease": "Asthma",
        "confidence_tier": "High",
        "severity_level": "Moderate",
    })

    response = FollowUpGuidanceResponse.model_validate(result)

    assert response.assessment_id == 25
    assert response.identified_condition == "Asthma"
    assert response.recommendations


def test_request_schema_normalizes_duplicate_symptoms():
    request = FollowUpGuidanceRequest(
        symptoms=[" Cough ", "cough", "Fever"]
    )

    assert request.symptoms == ["cough", "fever"]


def test_request_schema_rejects_blank_symptom():
    with pytest.raises(ValidationError):
        FollowUpGuidanceRequest(symptoms=[" "])


def test_request_schema_rejects_invalid_duration():
    with pytest.raises(ValidationError):
        FollowUpGuidanceRequest(duration_days=0)


def test_service_accepts_pydantic_request_object():
    request = FollowUpGuidanceRequest(
        predicted_disease="Asthma",
        confidence_tier="High",
        severity_level="Mild",
    )

    result = generate_follow_up_guidance(request)

    assert result["identified_condition"] == "Asthma"
    assert result["status"] == "routine_follow_up"


def test_response_contains_educational_disclaimer():
    result = generate_follow_up_guidance({
        "predicted_disease": "Asthma",
        "severity_level": "Mild",
    })

    assert "educational only" in result["disclaimer"].lower()
    assert "not clinically validated" in result["disclaimer"].lower()
