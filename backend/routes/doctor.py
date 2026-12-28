
import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.services.security import get_current_user, get_db
from backend.database.models import (
    User,
    PatientSymptom,
    DoctorPatientAssignment,
    ClinicalRecordDoctorAssignment,
    RiskAssessment,
    HealthReport,
)
from backend.app.models.profile import PatientProfile


router = APIRouter(
    prefix="/doctor",
    tags=["Doctor Dashboard"],
)


def require_doctor(current_user: User):
    if (current_user.role or "").lower() != "doctor":
        raise HTTPException(
            status_code=403,
            detail="Access denied. Doctor account required.",
        )


def get_doctor_patient_record_ids(db, doctor_id, patient_id):
    """Return clinical records specifically assigned to this doctor."""
    assignments = (
        db.query(ClinicalRecordDoctorAssignment)
        .filter(
            ClinicalRecordDoctorAssignment.doctor_id == doctor_id,
            ClinicalRecordDoctorAssignment.patient_id == patient_id,
        )
        .all()
    )

    return {
        assignment.patient_symptom_id
        for assignment in assignments
    }


def get_manual_assignment(db, doctor_id, patient_id):
    """Find an existing patient-level manual assignment."""
    return (
        db.query(DoctorPatientAssignment)
        .filter(
            DoctorPatientAssignment.doctor_id == doctor_id,
            DoctorPatientAssignment.patient_id == patient_id,
        )
        .first()
    )


@router.get("/patients")
def get_assigned_patients(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_doctor(current_user)

    manual_assignments = (
        db.query(DoctorPatientAssignment)
        .filter(
            DoctorPatientAssignment.doctor_id == current_user.id
        )
        .all()
    )

    clinical_assignments = (
        db.query(ClinicalRecordDoctorAssignment)
        .filter(
            ClinicalRecordDoctorAssignment.doctor_id == current_user.id
        )
        .all()
    )

    patient_ids = {
        assignment.patient_id
        for assignment in manual_assignments
    }

    patient_ids.update(
        assignment.patient_id
        for assignment in clinical_assignments
    )

    patients = []

    for patient_id in sorted(patient_ids):
        patient = db.query(User).filter(
            User.id == patient_id,
            User.role.ilike("patient"),
            User.is_active.is_(True),
        ).first()

        if not patient:
            continue

        profile = db.query(PatientProfile).filter(
            PatientProfile.user_id == patient.id
        ).first()

        assigned_record_ids = get_doctor_patient_record_ids(
            db,
            current_user.id,
            patient.id,
        )

        # If clinical assignments exist, show only those records.
        # Otherwise preserve the existing manual-assignment workflow.
        if assigned_record_ids:
            record_count = db.query(PatientSymptom).filter(
                PatientSymptom.id.in_(assigned_record_ids),
                PatientSymptom.user_id == patient.id,
            ).count()

        elif get_manual_assignment(
            db,
            current_user.id,
            patient.id,
        ):
            record_count = db.query(PatientSymptom).filter(
                PatientSymptom.user_id == patient.id
            ).count()

        else:
            continue

        assignment_dates = [
            assignment.assigned_at
            for assignment in clinical_assignments
            if assignment.patient_id == patient.id
        ]

        if not assignment_dates:
            assignment_dates = [
                assignment.assigned_at
                for assignment in manual_assignments
                if assignment.patient_id == patient.id
            ]

        patients.append({
            "patient_id": patient.id,
            "full_name": patient.full_name,
            "email": patient.email,
            "profile": {
                "age": profile.age,
                "gender": profile.gender,
                "contact_number": profile.contact_number,
                "address": profile.address,
                "blood_group": profile.blood_group,
                "emergency_contact": profile.emergency_contact,
            } if profile else None,
            "records_count": record_count,
            "assigned_at": min(assignment_dates) if assignment_dates else None,
        })

    return {
        "total": len(patients),
        "patients": patients,
    }


@router.get("/patients/{patient_id}")
def get_assigned_patient_details(
    patient_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_doctor(current_user)

    manual_assignment = get_manual_assignment(
        db,
        current_user.id,
        patient_id,
    )

    assigned_record_ids = get_doctor_patient_record_ids(
        db,
        current_user.id,
        patient_id,
    )

    # A doctor must have either a manual assignment or
    # at least one clinical-record-specific assignment.
    if not manual_assignment and not assigned_record_ids:
        raise HTTPException(
            status_code=403,
            detail="You are not authorized to access this patient.",
        )

    patient = db.query(User).filter(
        User.id == patient_id,
        User.role.ilike("patient"),
        User.is_active.is_(True),
    ).first()

    if not patient:
        raise HTTPException(
            status_code=404,
            detail="Patient not found.",
        )

    profile = db.query(PatientProfile).filter(
        PatientProfile.user_id == patient.id
    ).first()

    records_query = db.query(PatientSymptom).filter(
        PatientSymptom.user_id == patient.id
    )

    # Restrict automatically assigned cases to the exact
    # clinical records assigned to the current doctor.
    # This is deliberately conservative if both assignment
    # types exist for the same patient.
    if assigned_record_ids:
        records_query = records_query.filter(
            PatientSymptom.id.in_(assigned_record_ids)
        )

    records = records_query.order_by(
        PatientSymptom.created_at.desc()
    ).all()

    clinical_records = []

    for record in records:
        report = db.query(HealthReport).filter(
            HealthReport.user_id == patient.id,
            HealthReport.patient_symptom_id == record.id,
        ).order_by(
            HealthReport.created_at.desc()
        ).first()

        risk_record = db.query(RiskAssessment).filter(
            RiskAssessment.user_id == patient.id,
            RiskAssessment.patient_symptom_id == record.id,
        ).order_by(
            RiskAssessment.created_at.desc()
        ).first()

        report_data = {}

        if report:
            try:
                report_data = json.loads(
                    report.report_data or "{}"
                )
            except (TypeError, json.JSONDecodeError):
                report_data = {}

        risk_details = {}

        if risk_record:
            try:
                risk_details = json.loads(
                    risk_record.assessment_details or "{}"
                )
            except (TypeError, json.JSONDecodeError):
                risk_details = {}

        clinical_records.append({
            "id": record.id,
            "age": record.age,
            "gender": record.gender,
            "symptoms": record.symptoms,
            "duration_days": record.duration_days,
            "blood_pressure": record.blood_pressure,
            "cholesterol_level": record.cholesterol_level,
            "additional_notes": record.additional_notes,
            "created_at": record.created_at,
            "prediction": report_data.get("prediction"),
            "risk_assessment": {
                "severity_level": risk_record.severity_level,
                "risk_score": risk_record.risk_score,
                "risk_category": risk_record.risk_category,
                "emergency_flag": risk_record.emergency_flag,
                "assessment_details": risk_details,
            } if risk_record else report_data.get("risk_assessment"),
            "health_report": {
                "report_id": report.id,
                "report_title": report.report_title,
                "created_at": report.created_at,
            } if report else None,
        })

    return {
        "patient": {
            "id": patient.id,
            "full_name": patient.full_name,
            "email": patient.email,
        },
        "profile": {
            "age": profile.age,
            "gender": profile.gender,
            "contact_number": profile.contact_number,
            "address": profile.address,
            "blood_group": profile.blood_group,
            "emergency_contact": profile.emergency_contact,
        } if profile else None,
        "records_count": len(records),
        "clinical_records": clinical_records,
    }
