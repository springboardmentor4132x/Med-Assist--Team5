"""Tests for Module 5 Member 1 healthcare recommendations."""

import pytest
from pydantic import ValidationError

from module5.healthcare_recommendations.backend.services.healthcare_service import (
    generate_healthcare_recommendations,
)
from module5.healthcare_recommendations.backend.schemas.healthcare_schema import (
    HealthcareRecommendationRequest,
    HealthcareRecommendationResponse,
)


def test_known_condition_generates_condition_recommendations():
    result = generate_healthcare_recommendations({
        "assessment_id": 11,
        "predicted_disease": "Asthma",
        "confidence_tier": "High",
        "symptoms": ["cough"],
    })
    assert result["status"] == "condition_matched"
    assert result["identified_condition"] == "Asthma"
    assert len(result["recommendations"]) == 2
    assert result["emergency_priority"] is False


def test_condition_alias_maps_to_supported_condition():
    result = generate_healthcare_recommendations({
        "predicted_disease": "asthma",
    })
    assert result["identified_condition"] == "Asthma"
    assert result["status"] == "condition_matched"


def test_unknown_condition_uses_general_guidance():
    result = generate_healthcare_recommendations({
        "predicted_disease": "Unknown Condition",
    })
    assert result["status"] == "general_guidance"
    assert result["prediction_uncertain"] is True
    assert len(result["recommendations"]) == 2


@pytest.mark.parametrize("prediction", ["", "Unknown", "Negative", "Other"])
def test_uncertain_prediction_uses_general_guidance(prediction):
    result = generate_healthcare_recommendations({
        "predicted_disease": prediction,
    })
    assert result["prediction_uncertain"] is True
    assert result["status"] == "general_guidance"


def test_low_confidence_is_marked_uncertain():
    result = generate_healthcare_recommendations({
        "predicted_disease": "Asthma",
        "confidence_tier": "Low Confidence",
    })
    assert result["prediction_uncertain"] is True
    assert result["status"] == "condition_matched"


def test_emergency_flag_suppresses_routine_recommendations():
    result = generate_healthcare_recommendations({
        "predicted_disease": "Asthma",
        "emergency_detected": True,
    })
    assert result["status"] == "emergency_priority"
    assert result["emergency_priority"] is True
    assert result["recommendations"] == []
    assert result["emergency_warning"]


@pytest.mark.parametrize("level", ["urgent", "critical", "emergency", "high"])
def test_emergency_level_triggers_priority(level):
    result = generate_healthcare_recommendations({
        "predicted_disease": "Asthma",
        "emergency_level": level,
    })
    assert result["emergency_priority"] is True
    assert result["recommendations"] == []


def test_reported_chest_pain_triggers_emergency_priority():
    result = generate_healthcare_recommendations({
        "predicted_disease": "Asthma",
        "symptoms": ["chest pain"],
    })
    assert result["emergency_priority"] is True
    assert "chest pain" in result["matched_emergency_symptoms"]


@pytest.mark.parametrize("phrase", [
    "denies chest pain",
    "no chest pain",
    "without chest pain",
])
def test_negated_chest_pain_does_not_trigger_matcher(phrase):
    result = generate_healthcare_recommendations({
        "predicted_disease": "Asthma",
        "symptoms": [phrase],
    })
    assert result["emergency_priority"] is False


def test_unrelated_symptom_does_not_trigger_emergency():
    result = generate_healthcare_recommendations({
        "predicted_disease": "Asthma",
        "symptoms": ["runny nose"],
    })
    assert result["emergency_priority"] is False
    assert result["status"] == "condition_matched"


def test_response_can_be_validated_by_response_schema():
    result = generate_healthcare_recommendations({
        "assessment_id": 15,
        "predicted_disease": "Asthma",
        "symptoms": ["cough"],
    })
    response = HealthcareRecommendationResponse.model_validate(result)
    assert response.assessment_id == 15
    assert len(response.recommendations) == 2


def test_request_schema_normalizes_symptoms():
    request = HealthcareRecommendationRequest(
        predicted_disease="Asthma",
        symptoms=[" Cough ", "Fever"],
    )
    assert request.symptoms == ["cough", "fever"]


def test_request_schema_rejects_blank_symptom():
    with pytest.raises(ValidationError):
        HealthcareRecommendationRequest(symptoms=["   "])


def test_request_schema_rejects_invalid_duration():
    with pytest.raises(ValidationError):
        HealthcareRecommendationRequest(duration_days=0)
