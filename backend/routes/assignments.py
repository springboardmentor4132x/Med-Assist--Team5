import re

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.database.models import (
    User,
    PatientSymptom,
    RiskAssessment,
    DoctorPatientAssignment,
    ClinicalRecordDoctorAssignment,
)
from backend.services.security import get_current_user, get_db


router = APIRouter(
    prefix="/patient",
    tags=["Patient Doctor Assignment"],
)


class AutomaticAssignmentRequest(BaseModel):
    patient_symptom_id: int = Field(gt=0)
    disease: str = Field(min_length=1, max_length=120)
    category: str = Field(min_length=1, max_length=120)


SPECIALTY_MAP = {
    "cardiovascular disorder": [
        "cardiologist", "cardiology", "cardiogolist"
    ],
    "ischemic heart disease": [
        "cardiologist", "cardiology", "cardiogolist"
    ],
    "neurological neurovascular disorder": [
        "neurologist", "neurology"
    ],
    "cerebrovascular emergency": [
        "neurologist", "neurology"
    ],
    "lower respiratory infection": [
        "pulmonologist", "pulmonology", "respiratory medicine"
    ],
    "upper respiratory tract infection": [
        "pulmonologist", "pulmonology", "respiratory medicine"
    ],
    "viral respiratory infection": [
        "pulmonologist", "pulmonology", "respiratory medicine"
    ],
    "bronchial airway inflammation": [
        "pulmonologist", "pulmonology", "respiratory medicine"
    ],
    "chronic airway disease": [
        "pulmonologist", "pulmonology", "respiratory medicine"
    ],
    "chronic obstructive lung disease": [
        "pulmonologist", "pulmonology", "respiratory medicine"
    ],
    "coronavirus respiratory syndrome": [
        "pulmonologist", "pulmonology", "respiratory medicine"
    ],
    "gastrointestinal infection": [
        "gastroenterologist", "gastroenterology"
    ],
    "inflammatory bowel disease": [
        "gastroenterologist", "gastroenterology"
    ],
    "urological bacterial infection": [
        "urologist", "urology"
    ],
    "metabolic & endocrine disorder": [
        "endocrinologist", "endocrinology"
    ],
    "metabolic bone disorder": [
        "orthopedist", "orthopaedist", "orthopedics", "orthopaedics"
    ],
    "autoimmune joint disease": [
        "rheumatologist", "rheumatology"
    ],
    "systemic autoimmune disease": [
        "rheumatologist", "rheumatology"
    ],
    "acute surgical abdomen": [
        "general surgeon", "general surgery"
    ],
    "allergic atopic condition": [
        "allergist", "immunologist", "allergy specialist"
    ],
}


def normalize(value):
    return re.sub(r"[^a-z0-9]", "", (value or "").lower())

def find_existing_clinical_assignment(db, patient_symptom_id):
    return (
        db.query(ClinicalRecordDoctorAssignment, User)
        .join(
            User,
            User.id == ClinicalRecordDoctorAssignment.doctor_id,
        )
        .filter(
            ClinicalRecordDoctorAssignment.patient_symptom_id
            == patient_symptom_id,
        )
        .first()
    )

@router.post("/assignments/automatic")
def assign_patient_to_specialist(
    request: AutomaticAssignmentRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if (current_user.role or "").lower() != "patient":
        raise HTTPException(
            status_code=403,
            detail="Only patient accounts can request automatic assignment.",
        )

    patient_record = (
        db.query(PatientSymptom)
        .filter(
            PatientSymptom.id == request.patient_symptom_id,
            PatientSymptom.user_id == current_user.id,
        )
        .first()
    )

    if not patient_record:
        raise HTTPException(
            status_code=404,
            detail="The symptom record was not found for this patient.",
        )

    risk_assessment = (
        db.query(RiskAssessment)
        .filter(
            RiskAssessment.patient_symptom_id == patient_record.id,
            RiskAssessment.user_id == current_user.id,
        )
        .order_by(RiskAssessment.created_at.desc())
        .first()
    )

    if not risk_assessment:
        return {
            "status": "risk_assessment_required",
            "message": (
                "A completed risk assessment is required before "
                "specialist assignment."
            ),
            "assignment": None,
        }

    emergency_detected = bool(risk_assessment.emergency_flag)

    emergency_message = (
        "Emergency indicators were detected. Seek urgent medical "
        "attention immediately. Specialist assignment is for follow-up "
        "only and must not replace or delay emergency care."
        if emergency_detected
        else None
    )

       # Check assignment for this specific clinical record.
    existing = find_existing_clinical_assignment(
        db,
        patient_record.id,
    )

    if existing:
        assignment, doctor = existing

        # Reuse the existing assignment only when the doctor
        # is still active and still has the doctor role.
        if (
            (doctor.role or "").lower() == "doctor"
            and doctor.is_active
        ):
            return {
                "status": "already_assigned",
                "message": (
                    emergency_message
                    or "This clinical record already has a specialist assigned."
                ),
                "emergency_follow_up": emergency_detected,
                "priority": "emergency" if emergency_detected else "routine",
                "assignment": {
                    "assignment_id": assignment.id,
                    "doctor_id": doctor.id,
                    "doctor_name": doctor.full_name,
                    "specialization": doctor.specialization,
                    "assigned_at": assignment.assigned_at,
                },
            }

    # Determine the appropriate specialist.
    category_key = request.category.strip().lower()

    if category_key == "viral exanthematous disease":
        if patient_record.age < 18:
            accepted_specialties = [
                "pediatrician",
                "paediatrician",
                "pediatrics",
                "paediatrics",
                "pedritation",
            ]
        else:
            accepted_specialties = [
                "infectious disease specialist",
                "infectious diseases",
                "general physician",
                "general practitioner",
                "family physician",
            ]
    else:
        accepted_specialties = SPECIALTY_MAP.get(category_key)

    if not accepted_specialties:
        return {
            "status": "no_specialist_mapping",
            "message": (
                emergency_message
                or "No automatic specialist mapping is configured "
                   "for this predicted category."
            ),
            "emergency_follow_up": emergency_detected,
            "priority": "emergency" if emergency_detected else "routine",
            "disease": request.disease,
            "category": request.category,
            "assignment": None,
        }

    normalized_specialties = [
        normalize(item) for item in accepted_specialties
    ]

    doctors = (
        db.query(User)
        .filter(
            User.role.ilike("doctor"),
            User.is_active.is_(True),
            User.specialization.isnot(None),
        )
        .order_by(User.id.asc())
        .all()
    )

    eligible_doctors = [
        doctor
        for doctor in doctors
        if any(
            specialty in normalize(doctor.specialization)
            for specialty in normalized_specialties
        )
    ]

    if not eligible_doctors:
        return {
            "status": "no_matching_specialist",
            "message": (
                emergency_message
                or "No active doctor with the required specialization "
                   "is currently available."
            ),
            "emergency_follow_up": emergency_detected,
            "priority": "emergency" if emergency_detected else "routine",
            "required_specialties": accepted_specialties,
            "assignment": None,
        }

    # Balance workload using clinical-record assignments.
    doctor_loads = {}

    for doctor in eligible_doctors:
        doctor_loads[doctor.id] = (
            db.query(ClinicalRecordDoctorAssignment)
            .filter(
                ClinicalRecordDoctorAssignment.doctor_id == doctor.id
            )
            .count()
        )

    selected_doctor = min(
        eligible_doctors,
        key=lambda doctor: (doctor_loads[doctor.id], doctor.id),
    )

    # Create the clinical-record-specific assignment.

    # Create or update the clinical-record-specific assignment.
    try:
        if existing:
            # The previously assigned doctor is no longer available.
            # Reassign this clinical record to the selected active doctor.
            new_assignment = existing[0]
            new_assignment.doctor_id = selected_doctor.id
            new_assignment.emergency_follow_up = emergency_detected
        else:
            new_assignment = ClinicalRecordDoctorAssignment(
                patient_symptom_id=patient_record.id,
                patient_id=current_user.id,
                doctor_id=selected_doctor.id,
                emergency_follow_up=emergency_detected,
            )
            db.add(new_assignment)

        # Preserve the existing patient-level relationship used
        # by doctor, clinic, admin, and health-report workflows.




        db.commit()
        db.refresh(new_assignment)

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Automatic doctor assignment could not be saved.",
        )

    return {
        "status": "assigned",
        "message": (
            emergency_message
            or "A specialist has been assigned successfully."
        ),
        "emergency_follow_up": emergency_detected,
        "priority": "emergency" if emergency_detected else "routine",
        "disease": request.disease,
        "category": request.category,
        "assignment": {
            "assignment_id": new_assignment.id,
            "doctor_id": selected_doctor.id,
            "doctor_name": selected_doctor.full_name,
            "specialization": selected_doctor.specialization,
            "assigned_at": new_assignment.assigned_at,
        },
    }