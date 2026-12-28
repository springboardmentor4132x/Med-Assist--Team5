
import io
import json
from html import escape
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel
from sqlalchemy.orm import Session

from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)
from backend.database.models import (
    HealthReport,
    PatientSymptom,
    RiskAssessment,
    DoctorPatientAssignment,
    ClinicalRecordDoctorAssignment,
    User,
)
from backend.services.security import get_current_user, get_db


router = APIRouter(
    prefix="/api/health-reports",
    tags=["Module 6 - Health Reports"],
)


class HealthReportCreateRequest(BaseModel):
    patient_symptom_id: int
    prediction: Dict[str, Any]
    risk_assessment: Optional[Dict[str, Any]] = None
    recommendations: Optional[Dict[str, Any]] = None


@router.post("/")
def create_health_report(
    payload: HealthReportCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    patient = db.query(PatientSymptom).filter(
        PatientSymptom.id == payload.patient_symptom_id,
        PatientSymptom.user_id == current_user.id,
    ).first()

    if patient is None:
        raise HTTPException(
            status_code=404,
            detail="Patient record not found",
        )

    # Retrieve the detailed Module 4 risk assessment.
    risk_data = dict(payload.risk_assessment or {})
    assessment_id = risk_data.get("assessment_id")

    if assessment_id is not None:
        risk_record = db.query(RiskAssessment).filter(
            RiskAssessment.id == assessment_id,
            RiskAssessment.user_id == current_user.id,
            RiskAssessment.patient_symptom_id == patient.id,
        ).first()

        if risk_record is not None:
            try:
                assessment_details = json.loads(
                    risk_record.assessment_details or "{}"
                )
            except (TypeError, json.JSONDecodeError):
                assessment_details = {}

            severity = assessment_details.get(
                "severity_assessment", {}
            )
            emergency = assessment_details.get(
                "emergency_assessment", {}
            )
            score = assessment_details.get(
                "risk_score_assessment", {}
            )
            categorization = assessment_details.get(
                "risk_categorization", {}
            )

            risk_data.update({
                "severity_level": risk_record.severity_level,
                "risk_score": risk_record.risk_score,
                "risk_category": risk_record.risk_category,
                "emergency_flag": risk_record.emergency_flag,
                "emergency_detected": emergency.get(
                    "emergency_detected",
                    risk_record.emergency_flag,
                ),
                "emergency_level": emergency.get(
                    "emergency_level"
                ),
                "matched_symptoms": emergency.get(
                    "matched_symptoms", []
                ),
                "emergency_message": emergency.get("message"),
                "emergency_safety_notice": emergency.get(
                    "safety_notice"
                ),
                "severity_explanation": severity.get(
                    "severity_explanation"
                ),
                "category_explanation": categorization.get(
                    "category_explanation"
                ),
                "risk_score_breakdown": score.get(
                    "score_breakdown", {}
                ),
                "assessment_notice": assessment_details.get(
                    "assessment_notice"
                ),
                "risk_score_notice": score.get(
                    "calculation_notice"
                ),
                "categorization_notice": categorization.get(
                    "categorization_notice"
                ),
            })

    try:
        try:
            symptoms = json.loads(patient.symptoms)
        except (TypeError, json.JSONDecodeError):
            symptoms = patient.symptoms

        report_data = {
            "patient": {
                "patient_symptom_id": patient.id,
                "patient_name": current_user.full_name,
                "age": patient.age,
                "gender": patient.gender,
                "symptoms": symptoms,
                "duration_days": patient.duration_days,
                "blood_pressure": patient.blood_pressure,
                "cholesterol_level": patient.cholesterol_level,
                "additional_notes": patient.additional_notes,
                "submitted_at": (
                    patient.created_at.isoformat()
                    if patient.created_at else None
                ),
            },
            "prediction": payload.prediction,
            "risk_assessment": risk_data,
            "recommendations": payload.recommendations,
            "disclaimer": (
                "Educational demonstration only. This report is not a "
                "medical diagnosis or a substitute for professional care."
            ),
        }

        report = HealthReport(
            user_id=current_user.id,
            patient_symptom_id=patient.id,
            report_title="Patient Health Assessment Report",
            report_data=json.dumps(report_data, default=str),
        )

        db.add(report)
        db.commit()
        db.refresh(report)

        return {
            "message": "Health report created successfully",
            "report_id": report.id,
            "report_title": report.report_title,
            "created_at": report.created_at.isoformat(),
            "report_data": report_data,
        }

    except Exception as error:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to create health report",
        ) from error


@router.get("/")
def get_health_reports(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    reports = (
        db.query(HealthReport)
        .filter(HealthReport.user_id == current_user.id)
        .order_by(HealthReport.created_at.desc())
        .all()
    )

    return {
        "total_reports": len(reports),
        "reports": [
            {
                "report_id": report.id,
                "patient_symptom_id": report.patient_symptom_id,
                "report_title": report.report_title,
                "created_at": report.created_at.isoformat(),
            }
            for report in reports
        ],
    }


@router.get("/{report_id}")
def get_health_report(
    report_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    report = db.query(HealthReport).filter(
        HealthReport.id == report_id,
        HealthReport.user_id == current_user.id,
    ).first()

    if report is None:
        raise HTTPException(
            status_code=404,
            detail="Health report not found",
        )

    return {
        "report_id": report.id,
        "patient_symptom_id": report.patient_symptom_id,
        "report_title": report.report_title,
        "created_at": report.created_at.isoformat(),
        "report_data": json.loads(report.report_data),
    }

@router.get("/{report_id}/download")
def download_health_report(
    report_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    report = db.query(HealthReport).filter(
        HealthReport.id == report_id
    ).first()

    if report is None:
        raise HTTPException(
            status_code=404,
            detail="Health report not found",
        )

    user_role = (current_user.role or "").lower()

    if user_role == "doctor":
        clinical_assignments = (
            db.query(ClinicalRecordDoctorAssignment)
            .filter(
                ClinicalRecordDoctorAssignment.doctor_id
                == current_user.id,
                ClinicalRecordDoctorAssignment.patient_id
                == report.user_id,
            )
            .all()
        )

        if clinical_assignments:
            has_access = any(
                assignment.patient_symptom_id
                == report.patient_symptom_id
                for assignment in clinical_assignments
            )
        else:
            manual_assignment = (
                db.query(DoctorPatientAssignment)
                .filter(
                    DoctorPatientAssignment.doctor_id
                    == current_user.id,
                    DoctorPatientAssignment.patient_id
                    == report.user_id,
                )
                .first()
            )

            has_access = manual_assignment is not None

        if not has_access:
            raise HTTPException(
                status_code=404,
                detail="Health report not found",
            )

    elif user_role == "patient":
        if report.user_id != current_user.id:
            raise HTTPException(
                status_code=404,
                detail="Health report not found",
            )

    else:
        raise HTTPException(
            status_code=404,
            detail="Health report not found",
        )

    try:
        report_data = json.loads(report.report_data)
        buffer = io.BytesIO()

        # Enrich existing reports with the original Module 4 risk assessment.
        risk_data = report_data.get("risk_assessment") or {}
        assessment_id = risk_data.get("assessment_id")

        if assessment_id:
            risk_record = db.query(RiskAssessment).filter(
                RiskAssessment.id == assessment_id,
                RiskAssessment.user_id == report.user_id,
                RiskAssessment.patient_symptom_id
                == report.patient_symptom_id,
            ).first()

            if risk_record:
                try:
                    details = json.loads(
                        risk_record.assessment_details or "{}"
                    )
                except (TypeError, ValueError):
                    details = {}

                severity = details.get("severity_assessment") or {}
                emergency = details.get("emergency_assessment") or {}
                score = details.get("risk_score_assessment") or {}
                categorization = details.get("risk_categorization") or {}

                risk_data.update({
                    "severity_level": risk_record.severity_level,
                    "risk_score": risk_record.risk_score,
                    "risk_category": risk_record.risk_category,
                    "emergency_flag": risk_record.emergency_flag,
                    "assessment_id": risk_record.id,
                    "emergency_detected": emergency.get(
                        "emergency_detected",
                        risk_record.emergency_flag,
                    ),
                    "emergency_level": emergency.get("emergency_level"),
                    "matched_symptoms": emergency.get("matched_symptoms", []),
                    "emergency_message": emergency.get("message"),
                    "severity_explanation": severity.get(
                        "severity_explanation"
                    ),
                    "category_explanation": categorization.get(
                        "category_explanation"
                    ),
                    "score_breakdown": score.get("score_breakdown", {}),
                    "assessment_notice": details.get("assessment_notice"),
                    "severity_notice": severity.get("assessment_notice"),
                    "emergency_safety_notice": emergency.get("safety_notice"),
                    "calculation_notice": score.get("calculation_notice"),
                    "categorization_notice": categorization.get(
                        "categorization_notice"
                    ),
                })

                report_data["risk_assessment"] = risk_data

        document = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=18 * mm,
            leftMargin=18 * mm,
            topMargin=20 * mm,
            bottomMargin=20 * mm,
            title=report.report_title,
        )

        styles = getSampleStyleSheet()

        title_style = ParagraphStyle(
            "ReportTitle",
            parent=styles["Title"],
            fontSize=20,
            leading=25,
            alignment=TA_CENTER,
            textColor=colors.HexColor("#17365D"),
            spaceAfter=8,
        )

        heading_style = ParagraphStyle(
            "SectionHeading",
            parent=styles["Heading2"],
            fontSize=13,
            leading=17,
            textColor=colors.HexColor("#17365D"),
            spaceBefore=12,
            spaceAfter=7,
        )

        subheading_style = ParagraphStyle(
            "SubHeading",
            parent=styles["Heading3"],
            fontSize=10,
            leading=13,
            textColor=colors.HexColor("#24527A"),
            spaceBefore=7,
            spaceAfter=4,
        )

        body_style = ParagraphStyle(
            "ReportBody",
            parent=styles["BodyText"],
            fontSize=9,
            leading=13,
            spaceAfter=4,
            wordWrap="CJK",
        )

        small_style = ParagraphStyle(
            "SmallReportText",
            parent=body_style,
            fontSize=8,
            leading=11,
        )

        def make_paragraph(value, style=body_style):
            if value is None:
                value = "Not provided"

            safe_text = escape(str(value)).replace("\n", "<br/>")
            return Paragraph(safe_text, style)

        def display_value(value):
            if value is None:
                return "Not provided"

            if isinstance(value, bool):
                return "Yes" if value else "No"

            if isinstance(value, str):
                status_labels = {
                    "emergency_priority": "Emergency Priority",
                    "normal": "Normal",
                    "completed": "Completed",
                    "pending": "Pending",
                    "unavailable": "Unavailable",
                }

                normalized_value = value.strip().lower()

                if normalized_value in status_labels:
                    return status_labels[normalized_value]

            if isinstance(value, list):
                if not value:
                    return "None recorded"

                return ", ".join(
                    display_value(item) for item in value
                )

            if isinstance(value, dict):
                if not value:
                    return "None recorded"

                parts = []

                for key, item in value.items():
                    parts.append(
                        f"{key.replace('_', ' ').title()}: "
                        f"{display_value(item)}"
                    )

                return "; ".join(parts)

            return str(value)

        def add_section(title):
            story.append(
                Paragraph(escape(title), heading_style)
            )

        def add_subheading(title):
            story.append(
                Paragraph(escape(title), subheading_style)
            )

        def add_table(rows):
            if not rows:
                return

            table_data = [
                [
                    make_paragraph("Information", small_style),
                    make_paragraph("Details", small_style),
                ]
            ]

            for label, value in rows:
                table_data.append([
                    make_paragraph(label, small_style),
                    make_paragraph(
                        display_value(value),
                        small_style,
                    ),
                ])

            table = Table(
                table_data,
                colWidths=[45 * mm, 129 * mm],
                repeatRows=1,
            )

            table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0),
                 colors.HexColor("#DCE6F1")),
                ("TEXTCOLOR", (0, 0), (-1, 0),
                 colors.HexColor("#17365D")),
                ("GRID", (0, 0), (-1, -1), 0.4,
                 colors.HexColor("#D5DDE5")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 7),
                ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("BACKGROUND", (0, 1), (0, -1),
                 colors.HexColor("#F3F6F9")),
            ]))

            story.append(table)
            story.append(Spacer(1, 7))

        def add_bullet_list(items, empty_message):
            if not items:
                story.append(
                    make_paragraph(empty_message, small_style)
                )
                return

            for item in items:
                story.append(
                    make_paragraph(
                        "• " + display_value(item),
                        body_style,
                    )
                )

        def add_clean_suggestion_list(items, empty_message):
            if not items:
                story.append(
                    make_paragraph(empty_message, small_style)
                )
                return

            for item in items:
                if isinstance(item, dict):
                    title = item.get("title")

                    advice = (
                        item.get("advice")
                        or item.get("recommendation_text")
                        or item.get("text")
                    )

                    if title and advice:
                        text = f"{title}: {advice}"
                    else:
                        text = advice or title

                    if not text:
                        continue
                else:
                    text = str(item)

                story.append(
                    make_paragraph("• " + text, body_style)
                )

        def add_emergency_warning(message):
            warning_content = [
                make_paragraph("EMERGENCY WARNING", small_style),
                make_paragraph(message, body_style),
            ]

            warning_table = Table(
                [[warning_content]],
                colWidths=[174 * mm],
            )

            warning_table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1),
                 colors.HexColor("#FCE4E4")),
                ("BOX", (0, 0), (-1, -1), 1,
                 colors.HexColor("#C62828")),
                ("TEXTCOLOR", (0, 0), (-1, -1),
                 colors.HexColor("#8B0000")),
                ("LEFTPADDING", (0, 0), (-1, -1), 9),
                ("RIGHTPADDING", (0, 0), (-1, -1), 9),
                ("TOPPADDING", (0, 0), (-1, -1), 9),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]))

            story.append(warning_table)
            story.append(Spacer(1, 8))

        story = [
            Paragraph(
                escape(report.report_title),
                title_style,
            ),
            make_paragraph(
                "MedAssist AI | Patient Health Assessment",
                small_style,
            ),
            Spacer(1, 8),
            make_paragraph(f"Report ID: {report.id}"),
            make_paragraph(
                f"Generated: {report.created_at.isoformat()}"
            ),
            Spacer(1, 10),
        ]

        # 1. Patient information
        patient = report_data.get("patient") or {}

        add_section("1. Patient Information")

        add_table([
            ("Patient Name", patient.get("patient_name")),
            ("Patient Record ID", patient.get("patient_symptom_id")),
            ("Age", patient.get("age")),
            ("Gender", patient.get("gender")),
            ("Reported Symptoms", patient.get("symptoms")),
            ("Symptom Duration (days)", patient.get("duration_days")),
            ("Blood Pressure", patient.get("blood_pressure")),
            ("Cholesterol Level", patient.get("cholesterol_level")),
            ("Additional Notes", patient.get("additional_notes")),
            ("Submitted At", patient.get("submitted_at")),
        ])

        # 2. Disease prediction
        prediction_data = report_data.get("prediction") or {}

        prediction_result = (
            prediction_data.get("prediction_result") or {}
        )

        if not prediction_result:
            prediction_result = prediction_data

        primary = prediction_result.get("primary_prediction") or {}
        top_predictions = (
            prediction_result.get("top_predictions") or []
        )

        add_section("2. Disease Prediction")

        if prediction_data.get("message"):
            story.append(
                make_paragraph(prediction_data["message"])
            )

        if primary:
            add_subheading("Primary Prediction")

            add_table([
                ("Predicted Disease", primary.get("disease")),
                ("Category", primary.get("category")),
                ("Confidence Tier", primary.get("confidence_tier")),
                (
                    "Confidence Description",
                    primary.get("confidence_description"),
                ),
                ("Urgency", primary.get("urgency")),
                (
                    "Matched Symptoms",
                    primary.get("matched_symptoms"),
                ),
                ("Clinical Reason", primary.get("clinical_reason")),
                ("Possible Cause", primary.get("cause")),
                ("Pathophysiology", primary.get("pathophysiology")),
                (
                    "Recommended Action",
                    primary.get("recommended_action"),
                ),
            ])
        else:
            story.append(
                make_paragraph(
                    prediction_result.get(
                        "predicted_disease",
                        "Prediction information unavailable.",
                    )
                )
            )

        if top_predictions:
            add_subheading("Top Disease Matches")

            prediction_rows = [[
                make_paragraph("Rank", small_style),
                make_paragraph("Disease", small_style),
                make_paragraph(
                    "Experimental Model Score",
                    small_style,
                ),
                make_paragraph("Confidence Tier", small_style),
            ]]

            for item in top_predictions:
                prediction_rows.append([
                    make_paragraph(item.get("rank", "-"), small_style),
                    make_paragraph(
                        item.get("disease", "Not available"),
                        small_style,
                    ),
                    make_paragraph(
                        item.get("probability_percent")
                        or "Not available",
                        small_style,
                    ),
                    make_paragraph(
                        item.get("confidence_tier", "Not available"),
                        small_style,
                    ),
                ])

            prediction_table = Table(
                prediction_rows,
                colWidths=[15 * mm, 62 * mm, 55 * mm, 42 * mm],
                repeatRows=1,
            )

            prediction_table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0),
                 colors.HexColor("#DCE6F1")),
                ("GRID", (0, 0), (-1, -1), 0.4,
                 colors.HexColor("#D5DDE5")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]))

            story.append(prediction_table)
            story.append(Spacer(1, 7))

        prediction_notice = (
            prediction_result.get("notice")
            or prediction_data.get("notice")
        )

        if prediction_notice:
            story.append(
                make_paragraph(prediction_notice, small_style)
            )

        # 3. Risk assessment
        risk = report_data.get("risk_assessment") or {}

        add_section("3. Risk Assessment")

        if risk:
            matched_symptoms = risk.get("matched_symptoms")

            if isinstance(matched_symptoms, list):
                matched_symptoms_display = (
                    ", ".join(str(item) for item in matched_symptoms)
                    if matched_symptoms
                    else "None detected"
                )
            else:
                matched_symptoms_display = (
                    matched_symptoms or "Not provided"
                )

            add_table([
                ("Severity Level", risk.get("severity_level")),
                ("Severity Explanation", risk.get("severity_explanation")),
                ("Risk Category", risk.get("risk_category")),
                ("Risk Score", risk.get("risk_score")),
                ("Symptom Count", risk.get("symptom_count")),
                ("Duration (days)", risk.get("duration_days")),
                (
                    "Emergency Detected",
                    risk.get("emergency_detected"),
                ),
                ("Emergency Level", risk.get("emergency_level")),
                (
                    "Matched Emergency Symptoms",
                    matched_symptoms_display,
                ),
                (
                    "Emergency Message",
                    risk.get("emergency_message"),
                ),
                (
                    "Category Explanation",
                    risk.get("category_explanation"),
                ),
            ])

            breakdown = (
                risk.get("risk_score_breakdown")
                or risk.get("score_breakdown")
                or {}
            )

            if breakdown:
                add_subheading("Risk Score Breakdown")

                add_table([
                    (key.replace("_", " ").title(), value)
                    for key, value in breakdown.items()
                ])

            for notice_key in (
                "assessment_notice",
                "risk_score_notice",
                "categorization_notice",
                "emergency_safety_notice",
            ):
                notice = risk.get(notice_key)

                if notice:
                    story.append(
                        make_paragraph(notice, small_style)
                    )
        else:
            story.append(
                make_paragraph(
                    "Risk assessment information is unavailable."
                )
            )

        # 4. Emergency warning
        recommendations_data = (
            report_data.get("recommendations") or {}
        )

        healthcare = (
            recommendations_data.get("healthcare_recommendations")
            or {}
        )

        preventive = (
            recommendations_data.get("preventive_care") or {}
        )

        emergency_detected = bool(
            risk.get("emergency_detected")
            or risk.get("emergency_flag")
            or healthcare.get("emergency_priority")
            or preventive.get("emergency_priority")
        )

        if emergency_detected:
            warning_messages = [
                risk.get("emergency_message"),
                healthcare.get("emergency_warning"),
                preventive.get("emergency_warning"),
            ]

            warning_message = next(
                (
                    message for message in warning_messages
                    if message
                ),
                "An emergency-priority condition was detected. "
                "Seek urgent professional medical attention.",
            )

            add_section("Emergency Priority Notice")
            add_emergency_warning(warning_message)

        # 5. Healthcare recommendations
        add_section("4. Healthcare Recommendations")

        if healthcare:
            add_table([
                ("Status", healthcare.get("status")),
                (
                    "Identified Condition",
                    healthcare.get("identified_condition"),
                ),
                (
                    "Prediction Uncertain",
                    healthcare.get("prediction_uncertain"),
                ),
            ])

            if healthcare.get("message"):
                story.append(
                    make_paragraph(healthcare["message"])
                )

            add_subheading("Recommended Actions")

            add_clean_suggestion_list(
                healthcare.get("recommendations") or [],
                "No healthcare recommendations were generated "
                "for this assessment.",
            )
        else:
            story.append(
                make_paragraph(
                    "Healthcare recommendations are unavailable."
                )
            )

        # 6. Preventive care
        add_section("5. Preventive Care")

        if preventive:
            add_table([
                ("Status", preventive.get("status")),
                (
                    "Prediction Uncertain",
                    preventive.get("prediction_uncertain"),
                ),
            ])

            add_subheading("Identified Concerns")

            add_bullet_list(
                preventive.get("identified_concerns") or [],
                "No specific concerns were recorded.",
            )

            add_subheading("Preventive Suggestions")

            add_clean_suggestion_list(
                preventive.get("suggestions") or [],
                "No preventive suggestions were generated.",
            )

            if preventive.get("unmapped_conditions"):
                add_subheading(
                    "Conditions Requiring Further Review"
                )

                add_bullet_list(
                    preventive["unmapped_conditions"],
                    "None recorded.",
                )

        else:
            story.append(
                make_paragraph(
                    "Preventive care information is unavailable."
                )
            )

        # 7. Lifestyle advice
        lifestyle = (
            recommendations_data.get("lifestyle_advice") or {}
        )

        add_section("6. Lifestyle Advice")

        if lifestyle:
            categories = lifestyle.get("categories") or {}

            if categories:
                for category, advice in categories.items():
                    add_subheading(
                        category.replace("_", " ").title()
                    )

                    if isinstance(advice, list):
                        add_clean_suggestion_list(
                            advice,
                            "No advice recorded in this category.",
                        )
                    else:
                        story.append(
                            make_paragraph(display_value(advice))
                        )
            else:
                story.append(
                    make_paragraph(
                        "No lifestyle advice categories were generated."
                    )
                )

            if lifestyle.get("safety_notice"):
                story.append(
                    make_paragraph(
                        lifestyle["safety_notice"],
                        small_style,
                    )
                )

            if lifestyle.get("limitations"):
                story.append(
                    make_paragraph(
                        lifestyle["limitations"],
                        small_style,
                    )
                )
        else:
            story.append(
                make_paragraph(
                    "Lifestyle advice is unavailable."
                )
            )

        # 8. Medical disclaimer
        add_section("7. Important Medical Disclaimer")

        disclaimer = (
            "Educational demonstration only. Model predictions and "
            "prototype assessment scores are not medical diagnoses "
            "or clinically validated triage. This report does not "
            "replace professional medical evaluation, diagnosis, "
            "or treatment. Do not delay urgent medical care while "
            "using this application."
        )

        story.append(
            make_paragraph(disclaimer, small_style)
        )

        # Page number and footer
        def draw_page(canvas, doc):
            canvas.saveState()

            page_width, page_height = A4

            canvas.setStrokeColor(
                colors.HexColor("#D5DDE5")
            )

            canvas.line(
                18 * mm,
                15 * mm,
                page_width - 18 * mm,
                15 * mm,
            )

            canvas.setFont("Helvetica", 8)

            canvas.setFillColor(
                colors.HexColor("#64748B")
            )

            canvas.drawString(
                18 * mm,
                10 * mm,
                "MedAssist AI | Educational Health Report",
            )

            canvas.drawRightString(
                page_width - 18 * mm,
                10 * mm,
                f"Page {doc.page}",
            )

            canvas.restoreState()

        document.build(
            story,
            onFirstPage=draw_page,
            onLaterPages=draw_page,
        )

        pdf_content = buffer.getvalue()
        buffer.close()

        return Response(
            content=pdf_content,
            media_type="application/pdf",
            headers={
                "Content-Disposition":
                    f'attachment; filename="health_report_{report.id}.pdf"'
            },
        )

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail="Unable to generate PDF report",
        ) from error
