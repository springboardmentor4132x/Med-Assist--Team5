
"""
OUTPUT FORMATTING for Lifestyle Advice (Member 3).
Turns a GenerationResult into the JSON-friendly dict handed to Member 5.
"""
from typing import Optional

from .generator import GenerationResult
from .input_handler import LifestyleInput
from . import knowledge_base as kb

COMPONENT_NAME = "lifestyle_advice"

BASE_SAFETY_NOTICE = (
    "This is general lifestyle information from a preliminary assistance system. It is not a diagnosis "
    "and does not replace advice from a qualified healthcare professional. Lifestyle changes do not cure "
    "or treat any condition."
)
HIGH_CAUTION_NOTICE = (
    " Your assessment indicates a higher level of concern, so please seek appropriate medical evaluation. "
    "The suggestions below are only supportive and should not delay or replace that."
)
LIMITATIONS = (
    "Suggestions come from a predefined rule-based knowledge base of general wellness guidance. They have "
    "not been individually reviewed by a clinician and do not take into account your full medical history, "
    "allergies, medicines or other conditions."
)

CHILD_SLEEP_ADVICE = (
    "Follow a regular bedtime and wake-up routine and allow enough sleep for your age and individual needs. "
    "A parent or guardian can help maintain a consistent sleep schedule."
)

CHILD_SLEEP_REASON = (
    "Sufficient sleep supports growth, learning, recovery and general health in children and adolescents."
)

NEUTRAL_SLEEP_ADVICE = (
    "Maintain a regular sleep schedule and allow enough sleep to support your age and individual needs."
)

NEUTRAL_SLEEP_REASON = (
    "Consistent and sufficient sleep supports recovery and general health."
)


def _item(rule: kb.LifestyleRule, condition: Optional[str], symptoms, age=None) -> dict:
    advice = rule.advice
    reason = rule.reason

    # Replace adult-specific sleep advice when age is under 18
    # or when age is unavailable.
    if rule.id == "sleep_adequate":
        if age is not None and age < 18:
            advice = CHILD_SLEEP_ADVICE
            reason = CHILD_SLEEP_REASON
        elif age is None:
            advice = NEUTRAL_SLEEP_ADVICE
            reason = NEUTRAL_SLEEP_REASON

    if condition and condition in rule.conditions:
        basis = "condition_specific_general_guidance"
    elif not rule.is_general:
        basis = "symptom_based_general_guidance"
    else:
        basis = "general_wellness"

    return {
        "title": rule.title,
        "advice": advice,
        "reason": reason,
        "rule_id": rule.id,
        "basis": basis,
    }


def format_output(inp: LifestyleInput, result: GenerationResult) -> dict:
    notice = BASE_SAFETY_NOTICE + (
        HIGH_CAUTION_NOTICE if result.high_caution else ""
    )

    limitations = LIMITATIONS
    if result.matched_condition is None:
        limitations += (
            " Condition-specific guidance could not be determined, "
            "so general suggestions are shown."
        )

    return {
        "component": COMPONENT_NAME,
        "assessment_id": inp.assessment_id,
        "categories": {
            cat: [
                _item(r, result.matched_condition, inp.symptoms, inp.age)
                for r in result.selected[cat]
            ]
            for cat in kb.CATEGORIES
        },
        "safety_notice": notice,
        "limitations": limitations,
        "metadata": {
            "risk_category_received": inp.risk,
            "condition_recognised": result.matched_condition,
            "activity_mode": result.activity_mode,
            "high_caution": result.high_caution,
            "fallback_used": result.used_fallback,
            "input_notes": result.notes,
            "patient_age_received": inp.age,
            "validation_status": "general_guidance_not_clinically_reviewed",
        },
    }
