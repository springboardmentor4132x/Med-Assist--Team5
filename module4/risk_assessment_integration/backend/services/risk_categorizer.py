"""
Module 4 - Member 4: Educational Prototype Risk Categorization.

The category thresholds are illustrative project rules only.
They are not clinically validated.
"""


def categorize_risk(risk_score):
    """Convert an educational prototype score into a category."""

    if isinstance(risk_score, bool) or not isinstance(risk_score, (int, float)):
        raise ValueError("Risk score must be a number.")

    if not 0 <= risk_score <= 100:
        raise ValueError("Risk score must be between 0 and 100.")

    score = float(risk_score)

    if score < 30:
        category = "Low"
        explanation = (
            "The educational prototype score falls in the Low category."
        )
    elif score < 60:
        category = "Moderate"
        explanation = (
            "The educational prototype score falls in the Moderate category."
        )
    else:
        category = "High"
        explanation = (
            "The educational prototype score falls in the High category."
        )

    return {
        "risk_category": category,
        "category_explanation": explanation,
        "categorization_notice": (
            "Category is based on illustrative educational thresholds, "
            "not a clinically validated assessment."
        ),
    }
