"""
Module 4 - Member 2: Educational Prototype Risk Score Calculator.

IMPORTANT:
This is an educational software prototype only.
It is not clinically validated and must not be used for diagnosis,
medical risk prediction, or emergency triage.
"""


def calculate_risk_score(
    symptoms,
    duration_days,
    age,
    blood_pressure,
    cholesterol_level,
    severity_level,
):
    """Calculate a transparent educational prototype score from 0 to 100."""

    if not isinstance(symptoms, list) or not symptoms:
        raise ValueError("At least one symptom is required.")

    if any(not isinstance(item, str) or not item.strip() for item in symptoms):
        raise ValueError("Every symptom must be a non-empty string.")

    if not isinstance(duration_days, int) or isinstance(duration_days, bool):
        raise ValueError("Duration must be a whole number of days.")

    if duration_days < 1 or duration_days > 365:
        raise ValueError("Duration must be between 1 and 365 days.")

    if not isinstance(age, int) or isinstance(age, bool) or age < 0 or age > 120:
        raise ValueError("Age must be between 0 and 120.")

    severity = str(severity_level).strip().capitalize()
    if severity not in {"Mild", "Moderate", "Severe"}:
        raise ValueError("Severity must be Mild, Moderate, or Severe.")

    bp = str(blood_pressure).strip().capitalize()
    if bp not in {"Low", "Normal", "High"}:
        raise ValueError("Blood pressure must be Low, Normal, or High.")

    cholesterol = str(cholesterol_level).strip().capitalize()
    if cholesterol not in {"Low", "Normal", "High"}:
        raise ValueError("Cholesterol must be Low, Normal, or High.")

    unique_symptoms = {
        symptom.strip().casefold()
        for symptom in symptoms
    }
    symptom_count = len(unique_symptoms)

    severity_points = {
        "Mild": 5,
        "Moderate": 15,
        "Severe": 30,
    }[severity]

    if symptom_count <= 2:
        symptom_points = 0
    elif symptom_count <= 4:
        symptom_points = 10
    else:
        symptom_points = 20

    if duration_days <= 2:
        duration_points = 0
    elif duration_days <= 6:
        duration_points = 10
    else:
        duration_points = 20

    blood_pressure_points = {
        "Normal": 0,
        "Low": 5,
        "High": 10,
    }[bp]

    cholesterol_points = {
        "Normal": 0,
        "Low": 5,
        "High": 10,
    }[cholesterol]

    age_points = 10 if age >= 65 else 0

    breakdown = {
        "severity_points": severity_points,
        "symptom_points": symptom_points,
        "duration_points": duration_points,
        "blood_pressure_points": blood_pressure_points,
        "cholesterol_points": cholesterol_points,
        "age_points": age_points,
    }

    score = sum(breakdown.values())

    return {
        "risk_score": round(float(score), 2),
        "score_breakdown": breakdown,
        "score_maximum": 100,
        "unique_symptom_count": symptom_count,
        "calculation_notice": (
            "Educational prototype score only. "
            "This score is not clinically validated and must not "
            "be used for diagnosis or emergency triage."
        ),
    }
