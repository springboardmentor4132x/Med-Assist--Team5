
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.database.models import User
from backend.services.security import get_current_user, get_db

from module5.healthcare_recommendations.backend.services.healthcare_service import (
    generate_healthcare_recommendations,
)
from module5.preventive_care_suggestions.backend.schemas.preventive_care_schema import (
    PreventiveCareGenerateRequest,
)
from module5.preventive_care_suggestions.backend.services.preventive_care_service import (
    generate_preventive_care,
)
from backend.app.modules.recommendation.lifestyle_advice import (
    generate_lifestyle_advice,
)

router = APIRouter(
    prefix="/api/recommendations",
    tags=["Module 5 - Recommendation Integration"],
)


class RecommendationBundleRequest(BaseModel):
    patient: Dict[str, Any]
    prediction: Dict[str, Any]
    risk_assessment: Optional[Dict[str, Any]] = None


@router.post("/generate")
def generate_recommendation_bundle(
    payload: RecommendationBundleRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    patient = payload.patient
    prediction = payload.prediction
    risk = payload.risk_assessment or {}

    # Expanded prediction results are nested under prediction_result.
    prediction_data = prediction.get("prediction_result") or prediction

    predicted_disease = (
        prediction_data.get("prediction")
        or prediction_data.get("predicted_disease")
    )

    # Extract confidence from the actual expanded prediction structure.
    primary_prediction = prediction_data.get("primary_prediction") or {}

    confidence_tier = (
        primary_prediction.get("confidence_tier")
        or prediction_data.get("confidence_tier")
        or prediction_data.get("confidence")
    )

    matched_emergency = (
        risk.get("matched_emergency_symptoms")
        or risk.get("matched_symptoms")
        or []
    )

    emergency_detected = bool(risk.get("emergency_detected", False))
    emergency_level = risk.get("emergency_level")

    assessment = {
        **patient,
        "predicted_disease": predicted_disease,
        "prediction_outcome": prediction_data.get("prediction_outcome"),
        "confidence_tier": confidence_tier,
        "top_predictions": prediction_data.get("top_predictions", []),
        "emergency_detected": emergency_detected,
        "emergency_level": emergency_level,
        "matched_emergency_symptoms": matched_emergency,
        "risk_category": risk.get("risk_category"),
        "severity_level": risk.get("severity_level"),
    }

    try:
        healthcare = generate_healthcare_recommendations(assessment)

        preventive_payload = PreventiveCareGenerateRequest(
            assessment_id=patient.get("assessment_id"),
            predicted_disease=predicted_disease,
            prediction_outcome=assessment["prediction_outcome"],
            confidence_tier=assessment["confidence_tier"],
            top_predictions=assessment["top_predictions"],
            symptoms=patient.get("symptoms", []),
            age=patient.get("age"),
            gender=patient.get("gender"),
            blood_pressure=patient.get("blood_pressure"),
            cholesterol_level=patient.get("cholesterol_level"),
            duration_days=patient.get("duration_days"),
            emergency_detected=emergency_detected,
            emergency_level=emergency_level,
            matched_emergency_symptoms=matched_emergency,
        )

        preventive = generate_preventive_care(
            db=db,
            user=current_user,
            payload=preventive_payload,
        )

        # Suppress routine lifestyle advice during an emergency.
        if emergency_detected:
            lifestyle = {
                "component": "lifestyle_advice",
                "assessment_id": patient.get("assessment_id"),
                "categories": {},
                "safety_notice": (
                    "Routine lifestyle advice is suppressed due to emergency priority. "
                    "Seek immediate medical attention or contact local emergency services."
                ),
                "limitations": (
                    "Lifestyle guidance must not delay urgent medical evaluation."
                ),
                "metadata": {
                    "emergency_priority": True,
                    "validation_status": "suppressed_due_to_emergency_priority",
                },
            }
        else:
            lifestyle = generate_lifestyle_advice(assessment)

        return {
            "message": "Module 5 recommendation generation completed",
            "healthcare_recommendations": healthcare,
            "preventive_care": preventive,
            "lifestyle_advice": lifestyle,
            "medical_disclaimer": (
                "Educational demonstration only. These suggestions are not "
                "a diagnosis, prescription, or substitute for professional care."
            ),
        }

    except Exception as exc:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=(
                "Module 5 recommendation generation failed: "
                f"{type(exc).__name__}: {exc}"
            ),
        )
