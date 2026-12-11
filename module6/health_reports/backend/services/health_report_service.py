"""
Core business logic for Module 6: Patient Health Summary & Assessment History / Reports.
Enforces strict patient ownership, avoids duplicate reports for the same assessment,
and integrates actual Modules 1-5 records without fabricating missing outputs.
"""

from __future__ import annotations

from datetime import datetime, timezone
import math
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from backend.database.models import (
    HealthReport,
    PatientSymptom,
    User,
)
from module6.health_reports.backend.schemas.health_report_schema import (
    AssessmentHistoryItem,
    HealthReportDetailResponse,
    HealthReportGenerateRequest,
    HealthSummaryResponse,
    PaginatedHistoryResponse,
)
from module6.health_reports.backend.services.pdf_generator import (
    MANDATORY_PDF_DISCLAIMER,
    build_health_report_pdf,
)
from module6.health_reports.backend.services.upstream_adapters import (
    adapt_disease_prediction,
    adapt_follow_up_guidance,
    adapt_healthcare_recommendations,
    adapt_lifestyle_advice,
    adapt_patient_profile,
    adapt_recommendations,
    adapt_risk_assessment,
    parse_json_list,
    sanitize_prediction_snapshot,
)

PROJECT_ROOT = Path(__file__).resolve().parents[4]
GENERATED_REPORTS_DIR = PROJECT_ROOT / "generated_reports"


def ensure_patient_role(user: User) -> None:
    """Enforces existing RBAC rule restricting personal health report routes to patients."""
    if (user.role or "").strip().lower() != "patient":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access restricted to patient accounts.",
        )


def _get_authorized_symptom_record(
    db: Session,
    assessment_id: int,
    user_id: int,
) -> PatientSymptom:
    record = (
        db.query(PatientSymptom)
        .filter(PatientSymptom.id == assessment_id)
        .first()
    )
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Assessment #{assessment_id} was not found.",
        )
    if record.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to access another patient's assessment.",
        )
    return record


def _get_authorized_report_record(
    db: Session,
    report_id: int,
    user_id: int,
) -> HealthReport:
    report = (
        db.query(HealthReport)
        .filter(HealthReport.id == report_id)
        .first()
    )
    if report is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Health report #{report_id} was not found.",
        )
    if report.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to access another patient's health report.",
        )
    return report


def _build_detail_from_report(
    db: Session,
    user: User,
    report: HealthReport,
    symptom_record: PatientSymptom,
) -> HealthReportDetailResponse:
    profile = adapt_patient_profile(db, user, latest_symptom=symptom_record)
    pred_summary, _ = adapt_disease_prediction(
        db=db,
        user_id=user.id,
        assessment_id=symptom_record.id,
        disease_prediction_id=report.disease_prediction_id,
        prediction_snapshot_json=report.prediction_snapshot_json,
    )
    risk_summary, _, _ = adapt_risk_assessment(
        db=db,
        user_id=user.id,
        assessment_id=symptom_record.id,
        risk_assessment_id=report.risk_assessment_id,
        emergency_assessment_id=report.emergency_assessment_id,
    )
    rec_summary, _ = adapt_recommendations(
        db=db,
        user_id=user.id,
        assessment_id=symptom_record.id,
        preventive_care_id=report.preventive_care_id,
    )
    lifestyle_summary, _ = adapt_lifestyle_advice(
        db=db,
        user_id=user.id,
        assessment_id=symptom_record.id,
        lifestyle_advice_id=report.lifestyle_advice_id,
    )
    if lifestyle_summary is not None:
        rec_summary.lifestyle_advice = lifestyle_summary
        rec_summary.available = True
    hc_summary, _ = adapt_healthcare_recommendations(
        db=db,
        user_id=user.id,
        assessment_id=symptom_record.id,
        healthcare_recommendation_id=report.healthcare_recommendation_id,
    )
    if hc_summary is not None:
        rec_summary.healthcare_recommendations = hc_summary
        rec_summary.available = True
    fu_summary, _ = adapt_follow_up_guidance(
        db=db,
        user_id=user.id,
        assessment_id=symptom_record.id,
        follow_up_guidance_id=report.follow_up_guidance_id,
    )
    if fu_summary is not None:
        rec_summary.follow_up_guidance = fu_summary
        rec_summary.available = True

    return HealthReportDetailResponse(
        report_id=report.id,
        assessment_id=symptom_record.id,
        report_date=report.report_date,
        assessment_date=symptom_record.created_at,
        patient_profile=profile,
        submitted_symptoms=parse_json_list(symptom_record.symptoms),
        duration_days=symptom_record.duration_days,
        blood_pressure=symptom_record.blood_pressure or "Not available",
        cholesterol_level=symptom_record.cholesterol_level or "Not available",
        additional_notes=symptom_record.additional_notes or "Not available",
        disease_prediction=pred_summary,
        risk_assessment=risk_summary,
        recommendations=rec_summary,
        medical_disclaimer=MANDATORY_PDF_DISCLAIMER,
    )


def _build_history_item(
    db: Session,
    user_id: int,
    symptom_record: PatientSymptom,
    report: Optional[HealthReport],
) -> AssessmentHistoryItem:
    pred_summary, _ = adapt_disease_prediction(
        db=db,
        user_id=user_id,
        assessment_id=symptom_record.id,
        disease_prediction_id=report.disease_prediction_id if report else None,
        prediction_snapshot_json=report.prediction_snapshot_json if report else None,
    )
    risk_summary, _, _ = adapt_risk_assessment(
        db=db,
        user_id=user_id,
        assessment_id=symptom_record.id,
        risk_assessment_id=report.risk_assessment_id if report else None,
        emergency_assessment_id=report.emergency_assessment_id if report else None,
    )
    rec_summary, _ = adapt_recommendations(
        db=db,
        user_id=user_id,
        assessment_id=symptom_record.id,
        preventive_care_id=report.preventive_care_id if report else None,
    )
    lifestyle_summary, _ = adapt_lifestyle_advice(
        db=db,
        user_id=user_id,
        assessment_id=symptom_record.id,
        lifestyle_advice_id=report.lifestyle_advice_id if report else None,
    )
    if lifestyle_summary is not None:
        rec_summary.lifestyle_advice = lifestyle_summary
        rec_summary.available = True
    hc_summary, _ = adapt_healthcare_recommendations(
        db=db,
        user_id=user_id,
        assessment_id=symptom_record.id,
        healthcare_recommendation_id=report.healthcare_recommendation_id if report else None,
    )
    if hc_summary is not None:
        rec_summary.healthcare_recommendations = hc_summary
        rec_summary.available = True
    fu_summary, _ = adapt_follow_up_guidance(
        db=db,
        user_id=user_id,
        assessment_id=symptom_record.id,
        follow_up_guidance_id=report.follow_up_guidance_id if report else None,
    )
    if fu_summary is not None:
        rec_summary.follow_up_guidance = fu_summary
        rec_summary.available = True

    summary_parts: List[str] = []
    if rec_summary.suggestions:
        summary_parts.append(
            f"{len(rec_summary.suggestions)} preventive suggestion(s) "
            f"({', '.join(rec_summary.identified_concerns) or 'General'})"
        )
    elif rec_summary.status != "Not available" and rec_summary.status_message:
        summary_parts.append(rec_summary.status_message)
    if lifestyle_summary and lifestyle_summary.available:
        summary_parts.append(f"Lifestyle advice (activity: {lifestyle_summary.activity_mode})")
    if hc_summary and hc_summary.available:
        summary_parts.append("Healthcare care guidance")
    if fu_summary and fu_summary.available:
        summary_parts.append("Follow-up guidance")

    rec_text = "; ".join(summary_parts) if summary_parts else "Not available"

    if risk_summary.available:
        risk_cat = (
            risk_summary.risk_category
            if risk_summary.risk_category != "Not available"
            else (
                f"Severity: {risk_summary.severity_level}"
                if risk_summary.severity_level != "Not available"
                else "Not available"
            )
        )
    else:
        risk_cat = "Not available"

    return AssessmentHistoryItem(
        report_id=report.id if report else None,
        assessment_id=symptom_record.id,
        report_date=report.report_date if report else None,
        assessment_date=symptom_record.created_at,
        submitted_symptoms=parse_json_list(symptom_record.symptoms),
        duration_days=symptom_record.duration_days,
        disease_prediction_summary=(
            pred_summary.primary_prediction if pred_summary.available else "Not available"
        ),
        risk_category_summary=risk_cat,
        severity_level=risk_summary.severity_level,
        emergency_detected=risk_summary.emergency_detected,
        recommendation_summary=rec_text,
        has_generated_report=report is not None,
    )


def generate_or_get_health_report(
    db: Session,
    user: User,
    payload: HealthReportGenerateRequest,
) -> HealthReportDetailResponse:
    """
    Creates or retrieves the HealthReport for a patient's assessment_id.
    Prevents duplicate HealthReport records for the same (user_id, assessment_id).
    """
    ensure_patient_role(user)
    symptom_record = _get_authorized_symptom_record(db, payload.assessment_id, user.id)

    snapshot_json = sanitize_prediction_snapshot(payload.prediction_result)
    _, resolved_pred_id = adapt_disease_prediction(
        db=db,
        user_id=user.id,
        assessment_id=symptom_record.id,
    )
    _, resolved_risk_id, resolved_emg_id = adapt_risk_assessment(
        db=db,
        user_id=user.id,
        assessment_id=symptom_record.id,
    )
    _, resolved_prev_id = adapt_recommendations(
        db=db,
        user_id=user.id,
        assessment_id=symptom_record.id,
    )
    _, resolved_life_id = adapt_lifestyle_advice(
        db=db,
        user_id=user.id,
        assessment_id=symptom_record.id,
    )
    _, resolved_hc_id = adapt_healthcare_recommendations(
        db=db,
        user_id=user.id,
        assessment_id=symptom_record.id,
    )
    _, resolved_fu_id = adapt_follow_up_guidance(
        db=db,
        user_id=user.id,
        assessment_id=symptom_record.id,
    )

    existing = (
        db.query(HealthReport)
        .filter(
            HealthReport.user_id == user.id,
            HealthReport.assessment_id == symptom_record.id,
        )
        .first()
    )

    if existing is not None:
        updated = False
        if existing.prediction_snapshot_json is None and snapshot_json is not None:
            existing.prediction_snapshot_json = snapshot_json
            updated = True
        if existing.disease_prediction_id is None and resolved_pred_id is not None:
            existing.disease_prediction_id = resolved_pred_id
            updated = True
        if existing.risk_assessment_id is None and resolved_risk_id is not None:
            existing.risk_assessment_id = resolved_risk_id
            updated = True
        if existing.emergency_assessment_id is None and resolved_emg_id is not None:
            existing.emergency_assessment_id = resolved_emg_id
            updated = True
        if existing.preventive_care_id is None and resolved_prev_id is not None:
            existing.preventive_care_id = resolved_prev_id
            updated = True
        if existing.lifestyle_advice_id is None and resolved_life_id is not None:
            existing.lifestyle_advice_id = resolved_life_id
            updated = True
        if existing.healthcare_recommendation_id is None and resolved_hc_id is not None:
            existing.healthcare_recommendation_id = resolved_hc_id
            updated = True
        if existing.follow_up_guidance_id is None and resolved_fu_id is not None:
            existing.follow_up_guidance_id = resolved_fu_id
            updated = True
        if updated:
            existing.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
            db.commit()
            db.refresh(existing)
        return _build_detail_from_report(db, user, existing, symptom_record)

    now_utc = datetime.now(timezone.utc).replace(tzinfo=None)
    new_report = HealthReport(
        user_id=user.id,
        assessment_id=symptom_record.id,
        risk_assessment_id=resolved_risk_id,
        emergency_assessment_id=resolved_emg_id,
        preventive_care_id=resolved_prev_id,
        lifestyle_advice_id=resolved_life_id,
        healthcare_recommendation_id=resolved_hc_id,
        follow_up_guidance_id=resolved_fu_id,
        disease_prediction_id=resolved_pred_id,
        prediction_snapshot_json=snapshot_json,
        report_date=now_utc,
        created_at=now_utc,
        updated_at=now_utc,
    )
    db.add(new_report)
    db.commit()
    db.refresh(new_report)
    return _build_detail_from_report(db, user, new_report, symptom_record)


def get_health_summary(db: Session, user: User) -> HealthSummaryResponse:
    """Returns the authenticated patient's Health Summary dashboard payload."""
    ensure_patient_role(user)

    assessments = (
        db.query(PatientSymptom)
        .filter(PatientSymptom.user_id == user.id)
        .order_by(PatientSymptom.created_at.desc(), PatientSymptom.id.desc())
        .all()
    )
    reports = (
        db.query(HealthReport)
        .filter(HealthReport.user_id == user.id)
        .order_by(HealthReport.report_date.desc(), HealthReport.id.desc())
        .all()
    )
    report_by_assessment: Dict[int, HealthReport] = {
        r.assessment_id: r for r in reports
    }

    latest_symptom = assessments[0] if assessments else None
    profile = adapt_patient_profile(db, user, latest_symptom=latest_symptom)

    if not assessments:
        return HealthSummaryResponse(
            patient_profile=profile,
            total_assessments=0,
            total_generated_reports=0,
            latest_assessment_date=None,
            latest_status="No assessments recorded",
            latest_assessment=None,
            latest_unreported_assessment=None,
            previous_assessment_dates=[],
            medical_disclaimer=MANDATORY_PDF_DISCLAIMER,
        )

    latest_report = report_by_assessment.get(latest_symptom.id)
    latest_detail = (
        _build_detail_from_report(db, user, latest_report, latest_symptom)
        if latest_report is not None
        else None
    )
    latest_unreported = (
        None
        if latest_report is not None
        else _build_history_item(db, user.id, latest_symptom, None)
    )

    # Derive factual status from actual latest risk/emergency/report records
    latest_risk, _, _ = adapt_risk_assessment(
        db=db,
        user_id=user.id,
        assessment_id=latest_symptom.id,
        risk_assessment_id=latest_report.risk_assessment_id if latest_report else None,
        emergency_assessment_id=(
            latest_report.emergency_assessment_id if latest_report else None
        ),
    )
    if latest_risk.emergency_detected is True:
        latest_status = "Emergency Warning Flagged"
    elif latest_risk.available and latest_risk.severity_level != "Not available":
        latest_status = f"Assessed ({latest_risk.severity_level})"
    elif latest_report is not None:
        latest_status = "Report Generated"
    else:
        latest_status = "Symptoms Recorded"

    return HealthSummaryResponse(
        patient_profile=profile,
        total_assessments=len(assessments),
        total_generated_reports=len(reports),
        latest_assessment_date=latest_symptom.created_at,
        latest_status=latest_status,
        latest_assessment=latest_detail,
        latest_unreported_assessment=latest_unreported,
        previous_assessment_dates=[a.created_at for a in assessments],
        medical_disclaimer=MANDATORY_PDF_DISCLAIMER,
    )


def list_assessment_history(
    db: Session,
    user: User,
    page: int = 1,
    page_size: int = 10,
) -> PaginatedHistoryResponse:
    """Returns paginated assessment history ordered latest-first."""
    ensure_patient_role(user)

    base_query = db.query(PatientSymptom).filter(PatientSymptom.user_id == user.id)
    total_assessments = base_query.count()
    total_pages = max(1, math.ceil(total_assessments / page_size)) if total_assessments else 1

    records = (
        base_query.order_by(PatientSymptom.created_at.desc(), PatientSymptom.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    assessment_ids = [r.id for r in records]
    report_map: Dict[int, HealthReport] = {}
    if assessment_ids:
        matched_reports = (
            db.query(HealthReport)
            .filter(
                HealthReport.user_id == user.id,
                HealthReport.assessment_id.in_(assessment_ids),
            )
            .all()
        )
        report_map = {rep.assessment_id: rep for rep in matched_reports}

    items = [
        _build_history_item(db, user.id, rec, report_map.get(rec.id))
        for rec in records
    ]

    return PaginatedHistoryResponse(
        page=page,
        page_size=page_size,
        total_assessments=total_assessments,
        total_pages=total_pages,
        items=items,
    )


def get_health_report_detail(
    db: Session,
    user: User,
    report_id: int,
) -> HealthReportDetailResponse:
    """Retrieves a specific historical health report strictly for its owning patient."""
    ensure_patient_role(user)
    report = _get_authorized_report_record(db, report_id, user.id)
    symptom_record = _get_authorized_symptom_record(db, report.assessment_id, user.id)
    return _build_detail_from_report(db, user, report, symptom_record)


def generate_and_store_pdf(
    db: Session,
    user: User,
    report_id: int,
) -> Tuple[bytes, str]:
    """Generates a ReportLab PDF for an authorized report_id and returns (bytes, filename)."""
    ensure_patient_role(user)
    report = _get_authorized_report_record(db, report_id, user.id)
    symptom_record = _get_authorized_symptom_record(db, report.assessment_id, user.id)
    detail = _build_detail_from_report(db, user, report, symptom_record)

    all_dates = [
        row[0]
        for row in db.query(PatientSymptom.created_at)
        .filter(PatientSymptom.user_id == user.id)
        .order_by(PatientSymptom.created_at.desc(), PatientSymptom.id.desc())
        .all()
    ]

    pdf_bytes = build_health_report_pdf(detail, all_dates)
    filename = f"medassist_health_report_{report.id}.pdf"

    # Persist securely under generated_reports/ without exposing local filesystem paths in APIs
    try:
        GENERATED_REPORTS_DIR.mkdir(parents=True, exist_ok=True)
        target_path = GENERATED_REPORTS_DIR / filename
        target_path.write_bytes(pdf_bytes)
        if report.report_file_path != filename:
            report.report_file_path = filename
            report.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
            db.commit()
    except OSError:
        db.rollback()

    return pdf_bytes, filename
