from backend.app.api.endpoints.profile import router as profile_router
from backend.services.symptom_analyzer import analyze_symptoms
from backend.services.severity_evaluator import evaluate_severity
from backend.services.predict import predict_outcome
from backend.services.expanded_predict import (
    predict_outcome as predict_expanded_diseases
)

from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware

from pydantic import BaseModel, Field, field_validator
from typing import Optional

from pathlib import Path
from dotenv import load_dotenv

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

import os
import json

from backend.database.models import DiseasePrediction, PatientSymptom, User
from backend.services.security import get_current_user, get_db
from backend.routes.auth import router as auth_router
from backend.routes.admin import router as admin_router
from backend.routes.doctor import router as doctor_router
from backend.routes.clinic import router as clinic_router
from module6.health_reports.backend.routes.health_reports import (
    router as health_reports_router,
)
from module7.disease_prediction_analytics.backend.routes.disease_analytics import (
    router as disease_analytics_router,
)

# --------------------------------------------------
# 1. DATABASE CONFIGURATION
# --------------------------------------------------

env_path = Path(__file__).resolve().parent / ".env"
load_dotenv(env_path)

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise ValueError("DATABASE_URL not found in .env file")

engine = create_engine(DATABASE_URL)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)


# --------------------------------------------------
# 2. CREATE FASTAPI APPLICATION
# --------------------------------------------------

app = FastAPI(
    title="MedAssist AI",
    description="Medical Symptom Analysis System",
    version="1.0.0"
)


app.include_router(auth_router)
app.include_router(profile_router)
app.include_router(admin_router)
app.include_router(doctor_router)
app.include_router(clinic_router)
app.include_router(health_reports_router)
app.include_router(disease_analytics_router)

# --------------------------------------------------
# 3. CORS CONFIGURATION
# --------------------------------------------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)
# Symptoms supported by the current frontend and ML model
SUPPORTED_SYMPTOMS = {
    "fever",
    "cough",
    "fatigue",
    "difficulty breathing"
}





# --------------------------------------------------
# 4. SUPPORTED SYMPTOMS
# --------------------------------------------------

# --------------------------------------------------
# 4. SUPPORTED SYMPTOMS
# --------------------------------------------------

SUPPORTED_SYMPTOMS = {
    "fever",
    "headache",
    "cough",
    "fatigue",
    "nausea",
    "vomiting",
    "dizziness",
    "chest pain",
    "stomach pain",
    "joint pain",
    "skin rash",
    "weakness",
    "chills",
    "sore throat",
    "runny nose",
    "shortness of breath",
    "back pain",
    "muscle pain",
    "sweating",
    "loss of appetite",
    "blurred vision",
    "swelling",
    "insomnia",
    "anxiety",

    # Retain compatibility with the existing frontend and model
    "difficulty breathing"
}


# --------------------------------------------------
# 5. PATIENT SYMPTOM INPUT MODEL
# --------------------------------------------------

class SymptomRequest(BaseModel):

    age: int = Field(ge=0, le=120)

    gender: Optional[str] = Field(
        default=None,
        max_length=30
    )

    symptoms: list[str] = Field(min_length=1)

    duration_days: int = Field(ge=1, le=365)

    blood_pressure: str = "Normal"

    cholesterol_level: str = "Normal"

    additional_notes: Optional[str] = Field(
        default=None,
        max_length=500
    )

    @field_validator("symptoms", mode="before")
    @classmethod
    def validate_symptoms(cls, symptoms):

        if not isinstance(symptoms, list):
            raise ValueError("Symptoms must be provided as a list.")

        symptoms = [
            symptom.strip().lower()
            for symptom in symptoms
        ]

        if not symptoms:
            raise ValueError("At least one symptom is required.")

        if any(not symptom for symptom in symptoms):
            raise ValueError("Symptom names cannot be blank.")

        if len(symptoms) != len(set(symptoms)):
            raise ValueError("Duplicate symptoms are not allowed.")

        unsupported = [
            symptom for symptom in symptoms
            if symptom not in SUPPORTED_SYMPTOMS
        ]

        if unsupported:
            raise ValueError(
                f"Unsupported symptoms: {', '.join(unsupported)}."
            )

        return symptoms
class ExpandedPredictionRequest(BaseModel):
    patient_symptom_id: Optional[int] = Field(default=None, ge=1)

    patient_name: Optional[str] = Field(default=None, max_length=100)

    age: int = Field(ge=0, le=120)

    gender: str

    symptoms: list[str] = Field(min_length=1)

    blood_pressure: str = "Normal"

    cholesterol_level: str = "Normal"

    @field_validator("gender")
    @classmethod
    def validate_gender(cls, value):
        value = value.strip().capitalize()
        if value not in ["Male", "Female"]:
            raise ValueError("Gender must be Male or Female.")
        return value

    @field_validator("blood_pressure", "cholesterol_level")
    @classmethod
    def validate_health_levels(cls, value):
        value = value.strip().capitalize()
        if value not in ["Low", "Normal", "High"]:
            raise ValueError("Value must be Low, Normal or High.")
        return value

    @field_validator("symptoms")
    @classmethod
    def validate_expanded_symptoms(cls, value):
        cleaned = [symptom.strip() for symptom in value]

        if any(not symptom for symptom in cleaned):
            raise ValueError("Symptom names cannot be blank.")

        if len(cleaned) != len(set(s.lower() for s in cleaned)):
            raise ValueError("Duplicate symptoms are not allowed.")

        return cleaned

# --------------------------------------------------
# 6. HOME API
# --------------------------------------------------

@app.get("/")
def home():

    return {
        "message": "Welcome to MedAssist AI",
        "status": "Backend is running successfully"
    }


# --------------------------------------------------
# 7. HEALTH CHECK API
# --------------------------------------------------

@app.get("/health")
def health_check():

    return {
        "status": "healthy"
    }


# --------------------------------------------------
# 8. SUBMIT PATIENT SYMPTOMS API
# --------------------------------------------------

@app.post("/symptoms")
def submit_symptoms(
    patient: SymptomRequest,
    current_user: User = Depends(get_current_user)
):

    db = SessionLocal()

    try:
        new_patient = PatientSymptom(
            user_id=current_user.id,
            age=patient.age,
            gender=patient.gender,
            symptoms=json.dumps(patient.symptoms),
            duration_days=patient.duration_days,
            blood_pressure=patient.blood_pressure,
            cholesterol_level=patient.cholesterol_level,
            additional_notes=patient.additional_notes
        )

        db.add(new_patient)
        db.commit()
        db.refresh(new_patient)

        return {
            "message": "Symptoms saved successfully",
            "patient_id": new_patient.id,
            "patient_details": {
                "age": new_patient.age,
                "gender": new_patient.gender,
                "symptoms": patient.symptoms,
                "duration_days": new_patient.duration_days,
                "additional_notes": new_patient.additional_notes
            },
            "analysis_status": "Ready for future analysis"
        }

    except Exception:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to save symptoms to the database"
        )

    finally:
        db.close()


# --------------------------------------------------
# 9. GET ALL PATIENT RECORDS API
# --------------------------------------------------

@app.get("/patients")
def get_patients(
    current_user: User = Depends(get_current_user)
):

    db = SessionLocal()

    try:
        patients = db.query(PatientSymptom).filter(
            PatientSymptom.user_id == current_user.id
        ).order_by(
            PatientSymptom.id.desc()
        ).all()

        return {
            "total_records": len(patients),
            "patients": [
                {
                    "id": patient.id,
                    "age": patient.age,
                    "gender": patient.gender,
                    "symptoms": json.loads(patient.symptoms),
                    "duration_days": patient.duration_days,
                    "blood_pressure": patient.blood_pressure,
                    "cholesterol_level": patient.cholesterol_level,
                    "additional_notes": patient.additional_notes
                }
                for patient in patients
            ]
        }

    finally:
        db.close()


# --------------------------------------------------
# 10. GET ONE PATIENT RECORD API
# --------------------------------------------------

@app.get("/patients/{patient_id}")
def get_patient_by_id(
    patient_id: int,
    current_user: User = Depends(get_current_user)
):

    db = SessionLocal()

    try:
        patient = db.query(PatientSymptom).filter(
            PatientSymptom.id == patient_id,
            PatientSymptom.user_id == current_user.id
        ).first()

        if patient is None:
            raise HTTPException(
                status_code=404,
                detail="Patient record not found"
            )

        return {
            "id": patient.id,
            "age": patient.age,
            "gender": patient.gender,
            "symptoms": json.loads(patient.symptoms),
            "duration_days": patient.duration_days,
            "additional_notes": patient.additional_notes
        }

    finally:
        db.close()


# --------------------------------------------------
# 11. UPDATE PATIENT RECORD API
# --------------------------------------------------

@app.put("/patients/{patient_id}")
def update_patient(
    patient_id: int,
    updated_data: SymptomRequest,
    current_user: User = Depends(get_current_user)
):

    db = SessionLocal()

    try:
        patient = db.query(PatientSymptom).filter(
            PatientSymptom.id == patient_id,
            PatientSymptom.user_id == current_user.id
        ).first()

        if patient is None:
            raise HTTPException(
                status_code=404,
                detail="Patient record not found"
            )

        patient.age = updated_data.age
        patient.gender = updated_data.gender
        patient.symptoms = json.dumps(updated_data.symptoms)
        patient.duration_days = updated_data.duration_days
        patient.additional_notes = updated_data.additional_notes

        db.commit()
        db.refresh(patient)

        return {
            "message": "Patient record updated successfully",
            "patient_id": patient.id
        }

    except HTTPException:
        raise

    except Exception:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to update patient record"
        )

    finally:
        db.close()


# --------------------------------------------------
# 12. DELETE PATIENT RECORD API
# --------------------------------------------------

@app.delete("/patients/{patient_id}")
def delete_patient(
    patient_id: int,
    current_user: User = Depends(get_current_user)
):

    db = SessionLocal()

    try:
        patient = db.query(PatientSymptom).filter(
            PatientSymptom.id == patient_id,
            PatientSymptom.user_id == current_user.id
        ).first()

        if patient is None:
            raise HTTPException(
                status_code=404,
                detail="Patient record not found"
            )

        db.delete(patient)
        db.commit()

        return {
            "message": "Patient record deleted successfully",
            "patient_id": patient_id
        }

    except HTTPException:
        raise

    except Exception:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to delete patient record"
        )

    finally:
        db.close()


# --------------------------------------------------
# 13. ANALYZE PATIENT SYMPTOMS API

# --------------------------------------------------

@app.post("/analyze-symptoms")
def analyze_patient_symptoms(
    patient: SymptomRequest
):

    # 1. Analyze the reported symptoms
    analysis = analyze_symptoms(patient.symptoms)

    # 2. Evaluate severity using our Module 4 service
    severity_assessment = evaluate_severity(
        patient.symptoms,
        patient.duration_days
    )

    # 3. Return both analysis and severity assessment
    return {
        "message": "Symptom analysis completed",
        "age": patient.age,
        "symptoms": patient.symptoms,
        "duration_days": patient.duration_days,
        "analysis": analysis,
        "severity_assessment": severity_assessment
    }

# --------------------------------------------------
# 14. PREDICT PATIENT OUTCOME API
# --------------------------------------------------

@app.post("/predict")
def predict_patient_outcome(
    patient: SymptomRequest
):

    # Convert submitted symptoms into model features
    symptoms = [
        symptom.lower().strip()
        for symptom in patient.symptoms
    ]

    # Validate and normalize gender
    gender = (patient.gender or "").strip().lower()

    if gender not in ["female", "male"]:
        raise HTTPException(
            status_code=422,
            detail="Gender must be Female or Male."
        )

    gender = gender.capitalize()

    # Validate blood pressure
    blood_pressure = patient.blood_pressure.strip().capitalize()

    if blood_pressure not in ["Low", "Normal", "High"]:
        raise HTTPException(
            status_code=422,
            detail="Blood pressure must be Low, Normal, or High."
        )

    # Validate cholesterol
    cholesterol = patient.cholesterol_level.strip().capitalize()

    if cholesterol not in ["Low", "Normal", "High"]:
        raise HTTPException(
            status_code=422,
            detail="Cholesterol level must be Low, Normal, or High."
        )

    # Prepare patient data for prediction
    patient_data = {
        "Fever": "Yes" if "fever" in symptoms else "No",
        "Cough": "Yes" if "cough" in symptoms else "No",
        "Fatigue": "Yes" if "fatigue" in symptoms else "No",
       "Difficulty Breathing": (
    "Yes"
    if "difficulty breathing" in symptoms
    or "shortness of breath" in symptoms
    else "No"
),
        "Age": patient.age,
        "Gender": gender,
        "Blood Pressure": blood_pressure,
        "Cholesterol Level": cholesterol
    }

    # Generate prediction
    result = predict_outcome(patient_data)

    # Return prediction response
    return {
        "message": "Prediction completed",
        "patient_age": patient.age,
        "gender": gender,
        "symptoms": patient.symptoms,
        "blood_pressure": blood_pressure,
        "cholesterol_level": cholesterol,
        "prediction_result": result,
        "notice": (
            "Educational demonstration only. "
            "Not a medical diagnosis."
        )
    }
# --------------------------------------------------
# 15. EXPANDED DISEASE PREDICTION API
# --------------------------------------------------

@app.post("/predict-diseases")
def predict_expanded_patient_diseases(
    patient: ExpandedPredictionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    linked_symptom = None
    if patient.patient_symptom_id is not None:
        linked_symptom = (
            db.query(PatientSymptom)
            .filter(PatientSymptom.id == patient.patient_symptom_id)
            .first()
        )
        if linked_symptom is None:
            raise HTTPException(
                status_code=404,
                detail="Patient symptom record not found."
            )
        if linked_symptom.user_id != current_user.id:
            raise HTTPException(
                status_code=403,
                detail="You are not authorized to attach a prediction to another patient's assessment."
            )

    patient_data = {
        "patient_name": patient.patient_name,
        "age": patient.age,
        "gender": patient.gender,
        "symptoms": patient.symptoms,
        "blood_pressure": patient.blood_pressure,
        "cholesterol_level": patient.cholesterol_level
    }

    try:
        result = predict_expanded_diseases(patient_data)

        saved_prediction = DiseasePrediction(
            user_id=current_user.id,
            patient_symptom_id=linked_symptom.id if linked_symptom else None,
            predicted_disease=str(
                result.get("predicted_disease")
                or result.get("prediction")
                or "Unknown"
            ),
            confidence_tier=result.get("confidence"),
            category=result.get("category"),
            top_predictions_json=json.dumps(result.get("top_predictions") or []),
            notice=result.get("notice"),
            prediction_payload_json=json.dumps(result),
        )
        db.add(saved_prediction)
        db.commit()
        db.refresh(saved_prediction)

        return {
            "message": "Expanded disease prediction completed",
            "prediction_id": saved_prediction.id,
            "patient_symptom_id": saved_prediction.patient_symptom_id,
            "prediction_result": result,
            "notice": result["notice"]
        }

    except HTTPException:
        raise

    except ValueError as error:
        db.rollback()
        raise HTTPException(
            status_code=422,
            detail=str(error)
        )

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to generate expanded disease prediction."
        )