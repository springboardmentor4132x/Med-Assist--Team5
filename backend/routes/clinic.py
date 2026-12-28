
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func

from backend.services.security import get_current_user, get_db
from backend.database.models import (
    User,
    PatientSymptom,
    DoctorPatientAssignment,
    ClinicDoctorAssignment,
    ClinicalRecordDoctorAssignment,
)

router = APIRouter(prefix="/clinic", tags=["Clinic Management"])


# Verify that the logged-in account is a clinic
def get_current_clinic(
    current_user: User = Depends(get_current_user),
):
    if (current_user.role or "").lower() != "clinic":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Clinic access only",
        )
    return current_user


# Get the doctors associated with this clinic
def get_clinic_doctor_ids(db: Session, clinic_id: int):
    return {
        doctor_id
        for (doctor_id,) in db.query(
            ClinicDoctorAssignment.doctor_id
        ).filter(
            ClinicDoctorAssignment.clinic_id == clinic_id
        ).all()
    }


# 1. Clinic Dashboard Overview
@router.get("/dashboard")
def clinic_dashboard(
    db: Session = Depends(get_db),
    clinic: User = Depends(get_current_clinic),
):
    doctor_ids = get_clinic_doctor_ids(db, clinic.id)

    total_doctors = len(doctor_ids)

    patient_ids = set()

    if doctor_ids:
        manual_patient_ids = db.query(
            DoctorPatientAssignment.patient_id
        ).filter(
            DoctorPatientAssignment.doctor_id.in_(doctor_ids)
        ).distinct().all()

        clinical_patient_ids = db.query(
            ClinicalRecordDoctorAssignment.patient_id
        ).filter(
            ClinicalRecordDoctorAssignment.doctor_id.in_(doctor_ids)
        ).distinct().all()

        patient_ids.update(row[0] for row in manual_patient_ids)
        patient_ids.update(row[0] for row in clinical_patient_ids)

    return {
        "clinic": {
            "id": clinic.id,
            "name": clinic.full_name,
            "email": clinic.email,
        },
        "total_doctors": total_doctors,
        "total_patients": len(patient_ids),
    }


# 2. Doctors associated with this clinic
@router.get("/doctors")
def clinic_doctors(
    db: Session = Depends(get_db),
    clinic: User = Depends(get_current_clinic),
):
    doctors = db.query(User).join(
        ClinicDoctorAssignment,
        ClinicDoctorAssignment.doctor_id == User.id,
    ).filter(
        ClinicDoctorAssignment.clinic_id == clinic.id,
        User.role == "doctor",
    ).order_by(User.id.desc()).all()

    return {
        "items": [
            {
                "id": doctor.id,
                "full_name": doctor.full_name,
                "email": doctor.email,
                "is_active": doctor.is_active,
                "created_at": doctor.created_at,
            }
            for doctor in doctors
        ],
        "total": len(doctors),
    }


# 3. Patients assigned to doctors of this clinic
@router.get("/patients")
def clinic_patients(
    db: Session = Depends(get_db),
    clinic: User = Depends(get_current_clinic),
):
    doctor_ids = get_clinic_doctor_ids(db, clinic.id)

    patient_doctors = {}

    if doctor_ids:
        # Legacy manual patient-level assignments
        manual_assignments = db.query(
            DoctorPatientAssignment.patient_id,
            DoctorPatientAssignment.doctor_id,
        ).filter(
            DoctorPatientAssignment.doctor_id.in_(doctor_ids)
        ).all()

        for patient_id, doctor_id in manual_assignments:
            patient_doctors.setdefault(patient_id, doctor_id)

        # New automatic clinical-record assignments
        clinical_assignments = db.query(
            ClinicalRecordDoctorAssignment.patient_id,
            ClinicalRecordDoctorAssignment.doctor_id,
        ).filter(
            ClinicalRecordDoctorAssignment.doctor_id.in_(doctor_ids)
        ).order_by(
            ClinicalRecordDoctorAssignment.assigned_at.desc()
        ).all()

        for patient_id, doctor_id in clinical_assignments:
            # Prefer the latest clinical assignment for display
            patient_doctors[patient_id] = doctor_id

    items = []

    for patient_id, doctor_id in patient_doctors.items():
        patient = db.query(User).filter(
            User.id == patient_id,
            User.role == "patient",
        ).first()

        if not patient:
            continue

        doctor = db.query(User).filter(
            User.id == doctor_id,
            User.role == "doctor",
        ).first()

        items.append({
            "id": patient.id,
            "full_name": patient.full_name,
            "email": patient.email,
            "is_active": patient.is_active,
            "assigned_doctor_id": doctor_id,
            "assigned_doctor_name": doctor.full_name if doctor else None,
        })

    items.sort(key=lambda item: item["id"], reverse=True)

    return {
        "items": items,
        "total": len(items),
    }


# 4. Patient details - only within this clinic
@router.get("/patients/{patient_id}")
def clinic_patient_details(
    patient_id: int,
    db: Session = Depends(get_db),
    clinic: User = Depends(get_current_clinic),
):
    doctor_ids = get_clinic_doctor_ids(db, clinic.id)

    if not doctor_ids:
        raise HTTPException(
            status_code=404,
            detail="Patient not found in this clinic",
        )

    # Find clinical records assigned to doctors of this clinic
    clinical_assignments = db.query(
        ClinicalRecordDoctorAssignment
    ).filter(
        ClinicalRecordDoctorAssignment.patient_id == patient_id,
        ClinicalRecordDoctorAssignment.doctor_id.in_(doctor_ids),
    ).order_by(
        ClinicalRecordDoctorAssignment.assigned_at.desc()
    ).all()

    if clinical_assignments:
        # Record-level access: do not expose other patient records
        assigned_record_ids = {
            assignment.patient_symptom_id
            for assignment in clinical_assignments
        }

        assigned_doctor_id = clinical_assignments[0].doctor_id

        records = db.query(PatientSymptom).filter(
            PatientSymptom.user_id == patient_id,
            PatientSymptom.id.in_(assigned_record_ids),
        ).order_by(
            PatientSymptom.created_at.desc()
        ).all()

    else:
        # Preserve legacy manual patient-level access
        manual_assignment = db.query(
            DoctorPatientAssignment
        ).filter(
            DoctorPatientAssignment.patient_id == patient_id,
            DoctorPatientAssignment.doctor_id.in_(doctor_ids),
        ).first()

        if not manual_assignment:
            raise HTTPException(
                status_code=404,
                detail="Patient not found in this clinic",
            )

        assigned_doctor_id = manual_assignment.doctor_id

        records = db.query(PatientSymptom).filter(
            PatientSymptom.user_id == patient_id
        ).order_by(
            PatientSymptom.created_at.desc()
        ).all()

    patient = db.query(User).filter(
        User.id == patient_id,
        User.role == "patient",
    ).first()

    if not patient:
        raise HTTPException(
            status_code=404,
            detail="Patient not found",
        )

    doctor = db.query(User).filter(
        User.id == assigned_doctor_id,
        User.role == "doctor",
    ).first()

    return {
        "patient": {
            "id": patient.id,
            "full_name": patient.full_name,
            "email": patient.email,
            "is_active": patient.is_active,
        },
        "assigned_doctor": {
            "id": doctor.id,
            "full_name": doctor.full_name,
        } if doctor else None,
        "symptom_records": [
            {
                "id": record.id,
                "age": record.age,
                "gender": record.gender,
                "symptoms": record.symptoms,
                "duration_days": record.duration_days,
                "blood_pressure": record.blood_pressure,
                "cholesterol_level": record.cholesterol_level,
                "additional_notes": record.additional_notes,
                "created_at": record.created_at,
            }
            for record in records
        ],
    }


# 5. Clinic Profile
@router.get("/profile")
def clinic_profile(
    clinic: User = Depends(get_current_clinic),
):
    return {
        "id": clinic.id,
        "full_name": clinic.full_name,
        "email": clinic.email,
        "role": clinic.role,
        "is_active": clinic.is_active,
        "created_at": clinic.created_at,
    }
