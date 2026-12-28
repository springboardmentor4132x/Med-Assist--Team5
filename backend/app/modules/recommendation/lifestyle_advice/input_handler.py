
"""
INPUT HANDLING for Lifestyle Advice (Member 3).

Turns whatever the previous modules hand us (a dict, possibly incomplete or
messy) into a clean, predictable `LifestyleInput`. Never raises.

NOTE: No assessment schema was available in the repository, so we accept a
minimal documented shape and several common field-name aliases. Member 5 can
add more aliases in FIELD_ALIASES without touching any other file.

Minimal expected input:
{
    "assessment_id": "A-1001",                 # optional
    "predicted_condition": "Hypertension",     # optional
    "symptoms": ["headache", "dizziness"],     # optional
    "risk_category": "moderate",               # optional
    "age": 12                                  # optional
}

The risk value is READ ONLY: it comes from the risk assessment module and is
never calculated or changed here.
"""
from dataclasses import dataclass, field
from typing import Any, List, Optional

FIELD_ALIASES = {
    "assessment_id": ("assessment_id", "id"),
    "condition": ("predicted_condition", "predicted_disease", "disease", "condition"),
    "symptoms": ("symptoms", "symptom_list"),
    "risk": ("risk_category", "risk_level", "risk"),
    "age": ("age", "patient_age"),
}

# Different spellings of risk used by other modules -> our 3 levels.
RISK_NORMALISATION = {
    "low": "low", "minimal": "low", "mild": "low",
    "moderate": "moderate", "medium": "moderate",
    "high": "high", "severe": "high", "critical": "high", "very high": "high",
}


@dataclass
class LifestyleInput:
    assessment_id: Optional[str] = None
    condition: Optional[str] = None
    symptoms: List[str] = field(default_factory=list)
    risk: str = "unknown"
    age: Optional[int] = None
    warnings: List[str] = field(default_factory=list)


def _first_present(data: dict, names) -> Any:
    for name in names:
        if data.get(name) not in (None, "", [], {}):
            return data[name]
    return None


def _clean_text(value: Any) -> Optional[str]:
    if isinstance(value, dict):
        value = value.get("name") or value.get("label")
    if not isinstance(value, str):
        return None
    text = " ".join(value.strip().lower().replace("_", " ").split())
    return text or None


def _clean_symptoms(value: Any) -> List[str]:
    if isinstance(value, str):
        value = value.split(",")
    if not isinstance(value, (list, tuple, set)):
        return []
    result: List[str] = []
    for item in value:
        text = _clean_text(item)
        if text and text not in result:
            result.append(text)
    return result


def parse_assessment(assessment: Any) -> LifestyleInput:
    """Convert raw assessment data into a LifestyleInput. Never raises."""
    parsed = LifestyleInput()

    if not isinstance(assessment, dict) or not assessment:
        parsed.warnings.append("No usable assessment data was received.")
        return parsed

    raw_id = _first_present(assessment, FIELD_ALIASES["assessment_id"])
    parsed.assessment_id = str(raw_id) if raw_id is not None else None

    # Read and validate patient age when supplied.
    raw_age = _first_present(assessment, FIELD_ALIASES["age"])
    if raw_age is not None:
        try:
            # Reject booleans and non-integer values rather than silently
            # converting values such as 12.5 or True.
            if isinstance(raw_age, bool):
                raise ValueError

            age_value = int(raw_age)

            if isinstance(raw_age, float) and not raw_age.is_integer():
                raise ValueError

            if isinstance(raw_age, str) and str(age_value) != raw_age.strip():
                raise ValueError

            if 0 <= age_value <= 120:
                parsed.age = age_value
            else:
                parsed.warnings.append(
                    "Patient age is outside the accepted range."
                )
        except (TypeError, ValueError, OverflowError):
            parsed.warnings.append(
                "Patient age is invalid and was ignored."
            )

    parsed.condition = _clean_text(
        _first_present(assessment, FIELD_ALIASES["condition"])
    )
    if parsed.condition is None:
        parsed.warnings.append("Predicted condition is missing.")

    parsed.symptoms = _clean_symptoms(
        _first_present(assessment, FIELD_ALIASES["symptoms"])
    )
    if not parsed.symptoms:
        parsed.warnings.append("Symptoms are missing.")

    risk_text = _clean_text(
        _first_present(assessment, FIELD_ALIASES["risk"])
    )
    if risk_text in RISK_NORMALISATION:
        parsed.risk = RISK_NORMALISATION[risk_text]
    else:
        parsed.warnings.append(
            "Risk category is missing or not recognised."
        )

    return parsed
