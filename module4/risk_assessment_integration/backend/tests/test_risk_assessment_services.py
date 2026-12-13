import pytest

from module4.risk_assessment_integration.backend.services.risk_score_calculator import (
    calculate_risk_score,
)

from module4.risk_assessment_integration.backend.services.risk_categorizer import (
    categorize_risk,
)


def test_calculate_prototype_score():
    result = calculate_risk_score(
        symptoms=["Fever", "Cough", "Fatigue"],
        duration_days=4,
        age=30,
        blood_pressure="Normal",
        cholesterol_level="Normal",
        severity_level="Moderate",
    )

    assert result["risk_score"] == 35.0
    assert result["score_maximum"] == 100


def test_duplicate_symptoms_count_once():
    result = calculate_risk_score(
        symptoms=["Fever", "fever", "Cough"],
        duration_days=1,
        age=30,
        blood_pressure="Normal",
        cholesterol_level="Normal",
        severity_level="Mild",
    )

    assert result["unique_symptom_count"] == 2
    assert result["score_breakdown"]["symptom_points"] == 0


def test_high_prototype_score():
    result = calculate_risk_score(
        symptoms=["Fever", "Cough", "Fatigue", "Headache", "Pain"],
        duration_days=8,
        age=70,
        blood_pressure="High",
        cholesterol_level="High",
        severity_level="Severe",
    )

    assert result["risk_score"] == 100.0


def test_invalid_blood_pressure():
    with pytest.raises(ValueError):
        calculate_risk_score(
            symptoms=["Fever"],
            duration_days=1,
            age=30,
            blood_pressure="Unknown",
            cholesterol_level="Normal",
            severity_level="Mild",
        )


def test_low_category():
    assert categorize_risk(20)["risk_category"] == "Low"


def test_moderate_category():
    assert categorize_risk(35)["risk_category"] == "Moderate"


def test_high_category():
    assert categorize_risk(75)["risk_category"] == "High"


def test_category_boundary_values():
    assert categorize_risk(29)["risk_category"] == "Low"
    assert categorize_risk(30)["risk_category"] == "Moderate"
    assert categorize_risk(59)["risk_category"] == "Moderate"
    assert categorize_risk(60)["risk_category"] == "High"


def test_invalid_score():
    with pytest.raises(ValueError):
        categorize_risk(120)
