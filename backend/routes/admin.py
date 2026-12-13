import json
from datetime import datetime, date, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from backend.database.models import (
    User,
    PatientSymptom,
    DoctorPatientAssignment,
    ClinicDoctorAssignment,
    RiskAssessment,
    EmergencyAssessment,
    HealthReport,
)
from backend.services.security import (
    get_current_user,
    get_db,
    verify_password,
    get_password_hash,
)
from backend.services.performance_monitor import performance_monitor
from backend.schemas.user_schema import AdminUserCreate
router = APIRouter(prefix="/admin", tags=["Admin Management"])
ALLOWED_ROLES = {"patient", "doctor", "clinic", "admin"}


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    if (current_user.role or "").lower() != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator access is required.",
        )
    return current_user


def display_role(role: Optional[str]) -> str:
    return (role or "patient").title()


def user_payload(user: User) -> dict:
    return {
        "id": user.id,
        "full_name": user.full_name,
        "email": user.email,
        "role": display_role(user.role),
        "role_id": display_role(user.role),
        "is_active": bool(user.is_active),
        "created_at": user.created_at,
    }


def filtered_users(
    db: Session,
    role: Optional[str] = None,
    search: Optional[str] = None,
    account_status: Optional[str] = None,
):
    query = db.query(User)
    if role and role.lower() != "all":
        query = query.filter(func.lower(User.role) == role.strip().lower())
    if search:
        term = f"%{search.strip()}%"
        query = query.filter(or_(User.full_name.ilike(term), User.email.ilike(term)))
    if account_status and account_status.lower() != "all":
        query = query.filter(User.is_active == (account_status.lower() == "active"))
    return query


@router.get("/dashboard")
def dashboard(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    total = db.query(func.count(User.id)).scalar() or 0
    active = db.query(func.count(User.id)).filter(User.is_active.is_(True)).scalar() or 0
    inactive = total - active
    roles = ["Admin", "Doctor", "Clinic", "Patient"]
    distribution = []
    counts = {}
    for role in roles:
        count = db.query(func.count(User.id)).filter(
            func.lower(User.role) == role.lower()
        ).scalar() or 0
        counts[role] = count
        distribution.append({
            "role": role,
            "count": count,
            "percentage": round((count / total * 100), 1) if total else 0.0,
        })
    recent = db.query(User).order_by(User.created_at.desc()).limit(5).all()
    return {
        "total_users": total,
        "total_patients": counts["Patient"],
        "total_doctors": counts["Doctor"],
        "total_clinics": counts["Clinic"],
        "total_admins": counts["Admin"],
        "active_accounts": active,
        "inactive_accounts": inactive,
        "role_distribution": distribution,
        "recent_registrations": [user_payload(user) for user in recent],
    }

def count_records_by_date(db: Session, model, start_date=None, end_date=None):
    query = db.query(func.count(model.id))

    if start_date:
        start_datetime = datetime.combine(start_date, datetime.min.time())
        query = query.filter(model.created_at >= start_datetime)

    if end_date:
        end_datetime = datetime.combine(
            end_date + timedelta(days=1),
            datetime.min.time()
        )
        query = query.filter(model.created_at < end_datetime)

    return query.scalar() or 0


@router.get("/analytics/summary")
def analytics_summary(
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    if start_date and end_date and start_date > end_date:
        raise HTTPException(
            status_code=422,
            detail="Start date cannot be later than end date."
        )

    total_users = count_records_by_date(
        db, User, start_date, end_date
    )

    total_patients = db.query(func.count(User.id)).filter(
        func.lower(User.role) == "patient"
    )

    if start_date:
        total_patients = total_patients.filter(
            User.created_at >= datetime.combine(
                start_date, datetime.min.time()
            )
        )

    if end_date:
        total_patients = total_patients.filter(
            User.created_at < datetime.combine(
                end_date + timedelta(days=1),
                datetime.min.time()
            )
        )

    return {
        "total_users": total_users,
        "total_patients": total_patients.scalar() or 0,
        "total_symptom_assessments": count_records_by_date(
            db, PatientSymptom, start_date, end_date
        ),
        "total_risk_assessments": count_records_by_date(
            db, RiskAssessment, start_date, end_date
        ),
        "total_emergency_assessments": count_records_by_date(
            db, EmergencyAssessment, start_date, end_date
        ),
        "total_health_reports": count_records_by_date(
            db, HealthReport, start_date, end_date
        ),
        "date_filter": {
            "start_date": start_date,
            "end_date": end_date,
        },
    }

@router.get("/analytics/disease-distribution")
def disease_distribution_analytics(
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    if start_date and end_date and start_date > end_date:
        raise HTTPException(
            status_code=422,
            detail="Start date cannot be later than end date."
        )

    query = db.query(HealthReport)

    if start_date:
        query = query.filter(
            HealthReport.created_at >= datetime.combine(
                start_date, datetime.min.time()
            )
        )

    if end_date:
        query = query.filter(
            HealthReport.created_at < datetime.combine(
                end_date + timedelta(days=1),
                datetime.min.time()
            )
        )

    reports = query.all()

    disease_counts = {}
    score_ranges = {
        "0-20%": 0,
        "20-40%": 0,
        "40-60%": 0,
        "60-80%": 0,
        "80-100%": 0,
    }

    valid_predictions = 0
    invalid_predictions = 0

    for report in reports:
        try:
            report_data = json.loads(report.report_data)

            prediction_data = report_data.get("prediction") or {}
            prediction_result = (
                prediction_data.get("prediction_result") or {}
            )
            primary = prediction_result.get("primary_prediction") or {}

            disease = primary.get("disease")
            probability = primary.get("probability")

            if not disease:
                invalid_predictions += 1
                continue

            disease_counts[disease] = (
                disease_counts.get(disease, 0) + 1
            )
            valid_predictions += 1

            if isinstance(probability, (int, float)):
                if 0 <= probability <= 1:
                    percentage = probability * 100

                    if percentage < 20:
                        score_ranges["0-20%"] += 1
                    elif percentage < 40:
                        score_ranges["20-40%"] += 1
                    elif percentage < 60:
                        score_ranges["40-60%"] += 1
                    elif percentage < 80:
                        score_ranges["60-80%"] += 1
                    else:
                        score_ranges["80-100%"] += 1

        except (TypeError, ValueError, AttributeError):
            invalid_predictions += 1

    total = sum(disease_counts.values())

    distribution = [
        {
            "disease": disease,
            "count": count,
            "percentage": round(count / total * 100, 2)
            if total else 0,
        }
        for disease, count in sorted(
            disease_counts.items(),
            key=lambda item: item[1],
            reverse=True,
        )
    ]

    return {
        "total_reports": len(reports),
        "valid_predictions": valid_predictions,
        "invalid_predictions": invalid_predictions,
        "disease_distribution": distribution,
        "experimental_score_ranges": score_ranges,
        "date_filter": {
            "start_date": start_date,
            "end_date": end_date,
        },
        "notice": (
            "Analytics represent saved health reports only. "
            "Experimental model scores are not clinical probabilities."
        ),
    }


@router.get("/analytics/symptom-trends")
def symptom_trends_analytics(
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    if start_date and end_date and start_date > end_date:
        raise HTTPException(
            status_code=422,
            detail="Start date cannot be later than end date."
        )

    query = db.query(PatientSymptom)

    if start_date:
        query = query.filter(
            PatientSymptom.created_at >= datetime.combine(
                start_date, datetime.min.time()
            )
        )

    if end_date:
        query = query.filter(
            PatientSymptom.created_at < datetime.combine(
                end_date + timedelta(days=1),
                datetime.min.time()
            )
        )

    records = query.order_by(PatientSymptom.created_at.asc()).all()

    symptom_counts = {}
    combination_counts = {}
    weekly_trends = {}
    monthly_trends = {}
    invalid_records = 0

    for record in records:
        try:
            symptoms = (
                json.loads(record.symptoms)
                if isinstance(record.symptoms, str)
                else record.symptoms
            )

            if (
                not isinstance(symptoms, list)
                or not all(
                    isinstance(item, str) and item.strip()
                    for item in symptoms
                )
            ):
                invalid_records += 1
                continue

            normalized = sorted(set(
                item.strip().lower() for item in symptoms
            ))

            for symptom in normalized:
                symptom_counts[symptom] = (
                    symptom_counts.get(symptom, 0) + 1
                )

            if normalized:
                combination = " + ".join(normalized)
                combination_counts[combination] = (
                    combination_counts.get(combination, 0) + 1
                )

            if record.created_at:
                week = record.created_at.strftime("%Y-W%W")
                month = record.created_at.strftime("%Y-%m")

                weekly_trends[week] = weekly_trends.get(week, 0) + 1
                monthly_trends[month] = monthly_trends.get(month, 0) + 1

        except (TypeError, ValueError, AttributeError):
            invalid_records += 1

    total_valid = sum(combination_counts.values())

    frequent_symptoms = [
        {"symptom": symptom, "count": count}
        for symptom, count in sorted(
            symptom_counts.items(),
            key=lambda item: item[1],
            reverse=True,
        )[:15]
    ]

    common_combinations = [
        {"combination": combination, "count": count}
        for combination, count in sorted(
            combination_counts.items(),
            key=lambda item: item[1],
            reverse=True,
        )[:10]
    ]

    return {
        "total_assessments": len(records),
        "valid_assessments": total_valid,
        "invalid_records": invalid_records,
        "unique_symptoms": len(symptom_counts),
        "frequent_symptoms": frequent_symptoms,
        "common_symptom_combinations": common_combinations,
        "weekly_trends": [
            {"week": week, "assessments": count}
            for week, count in sorted(weekly_trends.items())
        ],
        "monthly_trends": [
            {"month": month, "assessments": count}
            for month, count in sorted(monthly_trends.items())
        ],
        "date_filter": {
            "start_date": start_date,
            "end_date": end_date,
        },
    }

@router.get("/analytics/healthcare-insights")
def healthcare_insights_analytics(
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    if start_date and end_date and start_date > end_date:
        raise HTTPException(
            status_code=422,
            detail="Start date cannot be later than end date."
        )

    def apply_date_filter(query, model):
        if start_date:
            query = query.filter(
                model.created_at >= datetime.combine(
                    start_date, datetime.min.time()
                )
            )

        if end_date:
            query = query.filter(
                model.created_at < datetime.combine(
                    end_date + timedelta(days=1),
                    datetime.min.time()
                )
            )

        return query

    risk_query = apply_date_filter(
        db.query(RiskAssessment), RiskAssessment
    )
    emergency_query = apply_date_filter(
        db.query(EmergencyAssessment), EmergencyAssessment
    )

    risks = risk_query.all()
    emergencies = emergency_query.all()

    severity_counts = {
        "Mild": 0,
        "Moderate": 0,
        "Severe": 0,
        "Uncategorized": 0,
    }

    category_counts = {
        "Low": 0,
        "Moderate": 0,
        "High": 0,
        "Uncategorized": 0,
    }

    for risk in risks:
        severity = (risk.severity_level or "").strip().title()
        category = (risk.risk_category or "").strip().title()

        if severity in severity_counts:
            severity_counts[severity] += 1
        else:
            severity_counts["Uncategorized"] += 1

        if category in category_counts:
            category_counts[category] += 1
        else:
            category_counts["Uncategorized"] += 1

    scores = [
        risk.risk_score
        for risk in risks
        if isinstance(risk.risk_score, (int, float))
        and not isinstance(risk.risk_score, bool)
    ]

    risk_emergency_flags = sum(
        1 for risk in risks if risk.emergency_flag
    )

    emergency_detected = sum(
        1 for emergency in emergencies
        if emergency.emergency_detected
    )

    emergency_levels = {}
    for emergency in emergencies:
        level = (emergency.emergency_level or "UNKNOWN").upper()
        emergency_levels[level] = emergency_levels.get(level, 0) + 1

    return {
        "total_risk_assessments": len(risks),
        "risk_severity_distribution": severity_counts,
        "risk_category_distribution": category_counts,
        "risk_emergency_flags": {
            "detected": risk_emergency_flags,
            "not_detected": len(risks) - risk_emergency_flags,
        },
        "risk_score_statistics": {
            "available_scores": len(scores),
            "missing_scores": len(risks) - len(scores),
            "average_score": round(sum(scores) / len(scores), 2)
            if scores else None,
        },
        "total_emergency_assessments": len(emergencies),
        "emergency_detected": emergency_detected,
        "emergency_not_detected": len(emergencies) - emergency_detected,
        "emergency_level_distribution": emergency_levels,
        "date_filter": {
            "start_date": start_date,
            "end_date": end_date,
        },
        "notice": (
            "Risk emergency flags and separate emergency assessments "
            "are reported independently and must not be combined."
        ),
    }

@router.get("/analytics/system-performance")
def system_performance_analytics(
    _admin: User = Depends(require_admin),
):
    """
    Returns live in-memory HTTP performance metrics.
    Admin access only.
    """
    metrics = performance_monitor.get_metrics()

    return {
        "monitoring_status": "active",
        "measurement_scope": "Current backend process",
        "performance_metrics": metrics,
        "limitations": [
            "Metrics reset whenever the backend restarts.",
            "Metrics are stored in application memory.",
            "Response times are measured by backend middleware.",
            "Concurrent-load benchmarking requires a separate test.",
            "Dashboard load time is not measured by this endpoint.",
        ],
    }


@router.get("/users")
def list_users(
    search: Optional[str] = Query(None),
    role: Optional[str] = Query(None),
    status_filter: Optional[str] = Query(None, alias="status"),
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    query = filtered_users(db, role, search, status_filter)
    total = query.count()
    users = query.order_by(User.id.asc()).offset((page - 1) * limit).limit(limit).all()
    return {
        "items": [user_payload(user) for user in users],
        "total": total,
        "page": page,
        "limit": limit,
        "total_pages": max(1, (total + limit - 1) // limit),
    }


@router.get("/users/{user_id}")
def user_details(
    user_id: int,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    data = user_payload(user)
    data.update({
        "patient_profile": None,
        "doctor_profile": None,
        "clinic_profile": None,
    })
    if (user.role or "").lower() == "patient":
        latest = db.query(PatientSymptom).filter(
            PatientSymptom.user_id == user.id
        ).order_by(PatientSymptom.created_at.desc()).first()
        if latest:
            data["patient_profile"] = {
                "gender": latest.gender,
                "latest_record_id": latest.id,
                "latest_record_date": latest.created_at,
            }
    return data


@router.put("/users/{user_id}")
def update_user(
    user_id: int,
    payload: dict,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    new_name = payload.get("full_name")
    new_email = payload.get("email")
    if new_name:
        user.full_name = str(new_name).strip()
    if new_email and new_email != user.email:
        duplicate = db.query(User).filter(User.email == new_email, User.id != user_id).first()
        if duplicate:
            raise HTTPException(status_code=400, detail="Email is already in use.")
        user.email = new_email
    db.commit()
    db.refresh(user)
    return user_payload(user)


@router.patch("/users/{user_id}/status")
def update_user_status(
    user_id: int,
    payload: dict,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    active = payload.get("is_active")
    if not isinstance(active, bool):
        raise HTTPException(status_code=422, detail="'is_active' must be true or false.")
    if not active and (user.role or "").lower() == "admin":
        active_admins = db.query(func.count(User.id)).filter(
            func.lower(User.role) == "admin",
            User.is_active.is_(True),
        ).scalar() or 0
        if active_admins <= 1:
            raise HTTPException(status_code=400, detail="Cannot deactivate the last active administrator.")
    if user.id == admin.id and not active:
        raise HTTPException(status_code=400, detail="You cannot deactivate your own account.")
    user.is_active = active
    db.commit()
    db.refresh(user)
    return user_payload(user)


@router.put("/users/{user_id}/role")
def update_user_role(
    user_id: int,
    payload: dict,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    target = str(payload.get("role_name", "")).strip().lower()
    if target not in ALLOWED_ROLES:
        raise HTTPException(status_code=400, detail="Role must be Patient, Doctor, Clinic, or Admin.")
    if user.role.lower() == "admin" and target != "admin":
        active_admins = db.query(func.count(User.id)).filter(
            func.lower(User.role) == "admin",
            User.is_active.is_(True),
        ).scalar() or 0
        if active_admins <= 1:
            raise HTTPException(status_code=400, detail="Cannot change the role of the last active administrator.")
    if user.id == admin.id and target != "admin":
        raise HTTPException(status_code=400, detail="You cannot remove your own administrator role.")
    user.role = target
    db.commit()
    db.refresh(user)
    return user_payload(user)


def role_listing(
    role: str,
    search: Optional[str],
    account_status: Optional[str],
    page: int,
    limit: int,
    db: Session,
):
    query = filtered_users(db, role, search, account_status)
    total = query.count()
    users = query.order_by(User.id.asc()).offset((page - 1) * limit).limit(limit).all()
    items = []
    for user in users:
        profile = {}
        if role == "patient":
            latest = db.query(PatientSymptom).filter(
                PatientSymptom.user_id == user.id
            ).order_by(PatientSymptom.created_at.desc()).first()
            profile = {
                "gender": latest.gender if latest else "Not specified",
                "date_of_birth": "Not recorded",
                "blood_group": "Not recorded",
                "emergency_contact": "Not recorded",
            }
        elif role == "doctor":
            profile = {
                "specialization": "Not recorded",
                "license_number": "Not recorded",
                "years_of_experience": 0,
            }
        else:
            profile = {
                "clinic_name": user.full_name,
                "address": "Not recorded",
                "contact_number": "Not recorded",
            }
        item = user_payload(user)
        item["profile"] = profile
        items.append(item)
    return {
        "items": items,
        "total": total,
        "page": page,
        "limit": limit,
        "total_pages": max(1, (total + limit - 1) // limit),
    }


@router.get("/patients")
def list_patients(
    search: Optional[str] = Query(None),
    status_filter: Optional[str] = Query(None, alias="status"),
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    return role_listing("patient", search, status_filter, page, limit, db)


@router.get("/doctors")
def list_doctors(
    search: Optional[str] = Query(None),
    status_filter: Optional[str] = Query(None, alias="status"),
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    return role_listing("doctor", search, status_filter, page, limit, db)


@router.get("/clinics")
def list_clinics(
    search: Optional[str] = Query(None),
    status_filter: Optional[str] = Query(None, alias="status"),
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    return role_listing("clinic", search, status_filter, page, limit, db)


@router.get("/account")
def get_admin_account(admin: User = Depends(require_admin)):
    return user_payload(admin)


@router.put("/account")
def update_admin_account(
    payload: dict,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    name = payload.get("full_name")
    email = payload.get("email")
    current_password = payload.get("current_password")
    new_password = payload.get("new_password")
    if name:
        admin.full_name = str(name).strip()
    if email and email != admin.email:
        duplicate = db.query(User).filter(User.email == email, User.id != admin.id).first()
        if duplicate:
            raise HTTPException(status_code=400, detail="Email is already in use.")
        admin.email = email
    if new_password:
        if not current_password or not verify_password(current_password, admin.hashed_password):
            raise HTTPException(status_code=400, detail="Current password is incorrect.")
        if len(new_password) < 8:
            raise HTTPException(status_code=400, detail="New password must contain at least 8 characters.")
        admin.hashed_password = get_password_hash(new_password)
    db.commit()
    db.refresh(admin)
    return user_payload(admin)

# --------------------------------------------------
# DOCTOR-PATIENT ASSIGNMENT MANAGEMENT
# --------------------------------------------------

@router.get("/assignments")
def list_assignments(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    assignments = db.query(DoctorPatientAssignment).order_by(
        DoctorPatientAssignment.assigned_at.desc()
    ).all()

    results = []

    for assignment in assignments:
        doctor = db.query(User).filter(
            User.id == assignment.doctor_id
        ).first()

        patient = db.query(User).filter(
            User.id == assignment.patient_id
        ).first()

        if doctor and patient:
            results.append({
                "id": assignment.id,
                "doctor_id": doctor.id,
                "doctor_name": doctor.full_name,
                "doctor_email": doctor.email,
                "patient_id": patient.id,
                "patient_name": patient.full_name,
                "patient_email": patient.email,
                "assigned_at": assignment.assigned_at,
            })

    return {"items": results, "total": len(results)}


@router.post("/assignments", status_code=201)
def create_assignment(
    payload: dict,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    doctor_id = payload.get("doctor_id")
    patient_id = payload.get("patient_id")

    if (
        not isinstance(doctor_id, int)
        or isinstance(doctor_id, bool)
        or not isinstance(patient_id, int)
        or isinstance(patient_id, bool)
    ):
        raise HTTPException(
            status_code=422,
            detail="Valid doctor_id and patient_id are required.",
        )

    if doctor_id == patient_id:
        raise HTTPException(
            status_code=400,
            detail="A doctor cannot be assigned as their own patient.",
        )

    doctor = db.query(User).filter(User.id == doctor_id).first()
    patient = db.query(User).filter(User.id == patient_id).first()

    if not doctor or (doctor.role or "").lower() != "doctor":
        raise HTTPException(status_code=404, detail="Doctor not found.")

    if not patient or (patient.role or "").lower() != "patient":
        raise HTTPException(status_code=404, detail="Patient not found.")

    if not doctor.is_active:
        raise HTTPException(status_code=400, detail="Doctor account is inactive.")

    if not patient.is_active:
        raise HTTPException(status_code=400, detail="Patient account is inactive.")

    existing = db.query(DoctorPatientAssignment).filter(
        DoctorPatientAssignment.doctor_id == doctor_id,
        DoctorPatientAssignment.patient_id == patient_id,
    ).first()

    if existing:
        raise HTTPException(
            status_code=409,
            detail="This patient is already assigned to this doctor.",
        )

    assignment = DoctorPatientAssignment(
        doctor_id=doctor_id,
        patient_id=patient_id,
    )

    db.add(assignment)
    db.commit()
    db.refresh(assignment)

    return {
        "message": "Patient assigned to doctor successfully.",
        "id": assignment.id,
        "doctor_id": doctor.id,
        "doctor_name": doctor.full_name,
        "patient_id": patient.id,
        "patient_name": patient.full_name,
        "assigned_at": assignment.assigned_at,
    }


@router.delete("/assignments/{assignment_id}")
def delete_assignment(
    assignment_id: int,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    assignment = db.query(DoctorPatientAssignment).filter(
        DoctorPatientAssignment.id == assignment_id
    ).first()

    if not assignment:
        raise HTTPException(
            status_code=404,
            detail="Assignment not found.",
        )

    db.delete(assignment)
    db.commit()

    return {"message": "Patient assignment removed successfully."}

# --------------------------------------------------
# CLINIC-DOCTOR ASSOCIATION MANAGEMENT
# --------------------------------------------------

@router.get("/clinic-assignments")
def list_clinic_assignments(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    assignments = db.query(ClinicDoctorAssignment).order_by(
        ClinicDoctorAssignment.assigned_at.desc()
    ).all()

    results = []

    for assignment in assignments:
        clinic = db.query(User).filter(
            User.id == assignment.clinic_id,
            User.role == "clinic",
        ).first()

        doctor = db.query(User).filter(
            User.id == assignment.doctor_id,
            User.role == "doctor",
        ).first()

        if clinic and doctor:
            results.append({
                "id": assignment.id,
                "clinic_id": clinic.id,
                "clinic_name": clinic.full_name,
                "clinic_email": clinic.email,
                "doctor_id": doctor.id,
                "doctor_name": doctor.full_name,
                "doctor_email": doctor.email,
                "assigned_at": assignment.assigned_at,
            })

    return {"items": results, "total": len(results)}


@router.post("/clinic-assignments", status_code=201)
def create_clinic_assignment(
    payload: dict,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    clinic_id = payload.get("clinic_id")
    doctor_id = payload.get("doctor_id")

    if (
        not isinstance(clinic_id, int)
        or isinstance(clinic_id, bool)
        or not isinstance(doctor_id, int)
        or isinstance(doctor_id, bool)
    ):
        raise HTTPException(
            status_code=422,
            detail="Valid clinic_id and doctor_id are required.",
        )

    clinic = db.query(User).filter(
        User.id == clinic_id,
        User.role == "clinic",
    ).first()

    doctor = db.query(User).filter(
        User.id == doctor_id,
        User.role == "doctor",
    ).first()

    if not clinic:
        raise HTTPException(status_code=404, detail="Clinic not found.")

    if not doctor:
        raise HTTPException(status_code=404, detail="Doctor not found.")

    if not clinic.is_active:
        raise HTTPException(status_code=400, detail="Clinic account is inactive.")

    if not doctor.is_active:
        raise HTTPException(status_code=400, detail="Doctor account is inactive.")

    existing = db.query(ClinicDoctorAssignment).filter(
        ClinicDoctorAssignment.clinic_id == clinic_id,
        ClinicDoctorAssignment.doctor_id == doctor_id,
    ).first()

    if existing:
        raise HTTPException(
            status_code=409,
            detail="This doctor is already associated with this clinic.",
        )

    assignment = ClinicDoctorAssignment(
        clinic_id=clinic_id,
        doctor_id=doctor_id,
    )

    db.add(assignment)
    db.commit()
    db.refresh(assignment)

    return {
        "message": "Doctor associated with clinic successfully.",
        "id": assignment.id,
        "clinic_id": clinic.id,
        "clinic_name": clinic.full_name,
        "doctor_id": doctor.id,
        "doctor_name": doctor.full_name,
        "assigned_at": assignment.assigned_at,
    }


@router.delete("/clinic-assignments/{assignment_id}")
def delete_clinic_assignment(
    assignment_id: int,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    assignment = db.query(ClinicDoctorAssignment).filter(
        ClinicDoctorAssignment.id == assignment_id
    ).first()

    if not assignment:
        raise HTTPException(
            status_code=404,
            detail="Clinic-doctor association not found.",
        )

    db.delete(assignment)
    db.commit()

    return {"message": "Doctor removed from clinic successfully."}
# ADMIN: CREATE PATIENT OR DOCTOR
@router.post("/users", status_code=status.HTTP_201_CREATED)
def create_user(
    user_data: AdminUserCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    existing_user = db.query(User).filter(
        User.email == user_data.email
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email is already registered.",
        )

    new_user = User(
        full_name=user_data.full_name,
        email=str(user_data.email),
        hashed_password=get_password_hash(user_data.password),
        role=user_data.role,
        is_active=True,
    )

    try:
        db.add(new_user)
        db.commit()
        db.refresh(new_user)

        return {
            "message": f"{user_data.role.title()} account created successfully.",
            "user": {
                "id": new_user.id,
                "full_name": new_user.full_name,
                "email": new_user.email,
                "role": new_user.role,
                "is_active": new_user.is_active,
            },
        }

    except Exception:
        db.rollback()
        raise
    # ADMIN: DELETE PATIENT OR DOCTOR
@router.delete("/users/{user_id}")
def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    user = db.query(User).filter(
        User.id == user_id
    ).first()

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found.",
        )

    if user.role not in ["patient", "doctor"]:
        raise HTTPException(
            status_code=400,
            detail="Only patient and doctor accounts can be deleted.",
        )

    try:
        if user.role == "patient":
            # Preserve symptom history but detach it from the deleted account
            db.query(PatientSymptom).filter(
                PatientSymptom.user_id == user_id
            ).update(
                {PatientSymptom.user_id: None},
                synchronize_session=False,
            )

            db.query(DoctorPatientAssignment).filter(
                DoctorPatientAssignment.patient_id == user_id
            ).delete(synchronize_session=False)

        elif user.role == "doctor":
            db.query(DoctorPatientAssignment).filter(
                DoctorPatientAssignment.doctor_id == user_id
            ).delete(synchronize_session=False)

            db.query(ClinicDoctorAssignment).filter(
                ClinicDoctorAssignment.doctor_id == user_id
            ).delete(synchronize_session=False)

        db.delete(user)
        db.commit()

        return {
            "message": f"{user.role.title()} account deleted successfully.",
            "deleted_user_id": user_id,
        }

    except Exception:
        db.rollback()
        raise