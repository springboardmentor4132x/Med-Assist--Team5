"""
PUBLIC INTERFACE for Lifestyle Advice (Member 3).

Member 5 only needs this one function:

    from app.modules.recommendation.lifestyle_advice import generate_lifestyle_advice
    advice = generate_lifestyle_advice(assessment_dict)

It always returns a dict (never raises).
"""
from typing import Any

from .formatter import format_output
from .generator import generate
from .input_handler import LifestyleInput, parse_assessment


def generate_lifestyle_advice(assessment: Any = None) -> dict:
    """Return lifestyle advice for an assessment dict (see input_handler.py for fields)."""
    try:
        parsed = parse_assessment(assessment)
        return format_output(parsed, generate(parsed))
    except Exception as exc:  # last-resort safety net: never crash the recommendation engine
        parsed = LifestyleInput(warnings=[f"Unexpected error handled safely: {type(exc).__name__}"])
        return format_output(parsed, generate(parsed))
