"""
ReportLab PDF generator for Module 6 Health Reports.
Produces multi-page, text-wrapped patient health summary reports from actual backend data.
"""

from __future__ import annotations

from datetime import datetime
from html import escape
from io import BytesIO
from typing import List

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from module6.health_reports.backend.schemas.health_report_schema import (
    HealthReportDetailResponse,
)

MANDATORY_PDF_DISCLAIMER = (
    "MedAssist AI provides preliminary health information for decision support only. "
    "AI-generated predictions and recommendations are not confirmed medical diagnoses "
    "and do not replace professional medical advice."
)


def _fmt_dt(dt: datetime | None) -> str:
    if dt is None:
        return "Not available"
    return dt.strftime("%Y-%m-%d %H:%M UTC")


def _p(text: object, style: ParagraphStyle) -> Paragraph:
    safe = escape(str(text if text is not None and str(text).strip() else "Not available"))
    return Paragraph(safe, style)


def build_health_report_pdf(
    detail: HealthReportDetailResponse,
    previous_dates: List[datetime],
) -> bytes:
    """Renders a structured multi-page ReportLab PDF and returns raw bytes."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        leftMargin=0.65 * inch,
        rightMargin=0.65 * inch,
        topMargin=0.65 * inch,
        bottomMargin=0.65 * inch,
        title=f"MedAssist AI Health Report #{detail.report_id}",
        author="MedAssist AI",
    )

    base = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "MedAssistTitle",
        parent=base["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=18,
        textColor=colors.HexColor("#087e8b"),
        spaceAfter=4,
    )
    subtitle_style = ParagraphStyle(
        "MedAssistSub",
        parent=base["Normal"],
        fontName="Helvetica",
        fontSize=10,
        textColor=colors.HexColor("#475569"),
        spaceAfter=12,
    )
    section_style = ParagraphStyle(
        "MedAssistSection",
        parent=base["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=12.5,
        textColor=colors.HexColor("#0f172a"),
        spaceBefore=12,
        spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "MedAssistBody",
        parent=base["Normal"],
        fontName="Helvetica",
        fontSize=9.5,
        leading=13.5,
        textColor=colors.HexColor("#1e293b"),
    )
    label_style = ParagraphStyle(
        "MedAssistLabel",
        parent=body_style,
        fontName="Helvetica-Bold",
        textColor=colors.HexColor("#334155"),
    )
    disclaimer_style = ParagraphStyle(
        "MedAssistDisclaimer",
        parent=body_style,
        fontName="Helvetica-Oblique",
        fontSize=9,
        leading=13,
        textColor=colors.HexColor("#7f1d1d"),
    )

    col_w = [2.1 * inch, 5.1 * inch]

    def kv_table(rows: list[tuple[str, object]]) -> Table:
        table_data = [[_p(k, label_style), _p(v, body_style)] for k, v in rows]
        t = Table(table_data, colWidths=col_w, repeatRows=0)
        t.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f1f5f9")),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ]
            )
        )
        return t

    elements = [
        Paragraph("MedAssist AI", title_style),
        Paragraph("Patient Health Summary &amp; Assessment Report", subtitle_style),
        kv_table(
            [
                ("Report ID", f"#{detail.report_id}"),
                ("Assessment ID", f"#{detail.assessment_id}"),
                ("Assessment Date & Time", _fmt_dt(detail.assessment_date)),
                ("Report Generated", _fmt_dt(detail.report_date)),
            ]
        ),
        Spacer(1, 10),
        Paragraph("1. Patient Information", section_style),
        kv_table(
            [
                ("Full Name", detail.patient_profile.full_name),
                ("Email", detail.patient_profile.email),
                (
                    "Age",
                    f"{detail.patient_profile.age} years"
                    if detail.patient_profile.age is not None
                    else "Not available",
                ),
                ("Gender", detail.patient_profile.gender or "Not available"),
                ("Blood Group", detail.patient_profile.blood_group or "Not available"),
                ("Contact Number", detail.patient_profile.contact_number or "Not available"),
            ]
        ),
        Paragraph("2. Submitted Symptoms &amp; Clinical Context", section_style),
        kv_table(
            [
                (
                    "Submitted Symptoms",
                    ", ".join(detail.submitted_symptoms)
                    if detail.submitted_symptoms
                    else "Not available",
                ),
                ("Symptom Duration", f"{detail.duration_days} day(s)"),
                ("Blood Pressure", detail.blood_pressure or "Not available"),
                ("Cholesterol Level", detail.cholesterol_level or "Not available"),
                ("Additional Notes", detail.additional_notes or "Not available"),
            ]
        ),
        Paragraph("3. Disease Prediction Results (Module 3)", section_style),
    ]

    pred = detail.disease_prediction
    if pred.available:
        pred_rows: list[tuple[str, object]] = [
            ("Primary Output", pred.primary_prediction),
            ("Model Tier", pred.confidence_tier),
            ("Category", pred.category),
        ]
        if pred.top_predictions:
            formatted_matches = "; ".join(
                f"{idx}. {m.disease} ({m.probability_percent or 'Score not available'})"
                for idx, m in enumerate(pred.top_predictions, start=1)
            )
            pred_rows.append(("Top Model Matches", formatted_matches))
        if pred.notice:
            pred_rows.append(("Model Notice", pred.notice))
        elements.append(kv_table(pred_rows))
    else:
        elements.append(
            _p(
                "Disease prediction outputs: Not available for this assessment.",
                body_style,
            )
        )

    elements.append(Paragraph("4. Risk &amp; Emergency Assessment (Module 4)", section_style))
    risk = detail.risk_assessment
    if risk.available:
        elements.append(
            kv_table(
                [
                    ("Severity Level", risk.severity_level),
                    ("Risk Category", risk.risk_category),
                    (
                        "Risk Score",
                        str(risk.risk_score)
                        if risk.risk_score is not None
                        else "Not available",
                    ),
                    (
                        "Emergency Detected",
                        "Yes"
                        if risk.emergency_detected is True
                        else ("No" if risk.emergency_detected is False else "Not available"),
                    ),
                    ("Emergency Level", risk.emergency_level),
                    (
                        "Matched Emergency Symptoms",
                        ", ".join(risk.matched_emergency_symptoms)
                        if risk.matched_emergency_symptoms
                        else "None",
                    ),
                ]
            )
        )
    else:
        elements.append(
            _p("Risk assessment results: Not available for this assessment.", body_style)
        )

    elements.append(Paragraph("5. Healthcare &amp; Preventive Recommendations (Module 5)", section_style))
    recs = detail.recommendations
    if recs.available and recs.suggestions:
        rec_rows: list[tuple[str, object]] = []
        for idx, item in enumerate(recs.suggestions, start=1):
            rec_rows.append(
                (
                    f"Suggestion {idx} ({item.condition_name})",
                    f"{item.recommendation_text} | Relevance: "
                    f"{item.relevance_reason or 'Not available'} | Source: {item.source}",
                )
            )
        elements.append(kv_table(rec_rows))
    elif recs.available and recs.status_message:
        elements.append(_p(recs.status_message, body_style))
    elif not (
        (recs.lifestyle_advice and recs.lifestyle_advice.available)
        or (recs.healthcare_recommendations and recs.healthcare_recommendations.available)
        or (recs.follow_up_guidance and recs.follow_up_guidance.available)
    ):
        elements.append(
            _p(
                "Healthcare recommendations: Not available for this assessment.",
                body_style,
            )
        )

    if recs.healthcare_recommendations and recs.healthcare_recommendations.available:
        hc = recs.healthcare_recommendations
        hc_rows: list[tuple[str, object]] = [
            (
                "Healthcare Guidance Status",
                f"{hc.clinical_specification_status} (No medications/dosages generated)",
            )
        ]
        for item in (hc.general_care_guidance or [])[:4]:
            hc_rows.append((item.get("title", "Guidance"), item.get("guidance", "")))
        elements.append(Spacer(1, 6))
        elements.append(kv_table(hc_rows))

    if recs.lifestyle_advice and recs.lifestyle_advice.available:
        life = recs.lifestyle_advice
        life_rows: list[tuple[str, object]] = [
            (
                "Lifestyle Activity Mode",
                f"{life.activity_mode} | High Caution: {'Yes' if life.high_caution else 'No'} "
                f"| Risk Input: {life.risk_category_received} "
                "(General guidance, not clinically reviewed)",
            )
        ]
        for cat_key, cat_items in (life.categories or {}).items():
            if cat_items:
                titles = "; ".join(
                    f"{it.get('title', '')}: {it.get('advice', '')}"
                    for it in cat_items[:2]
                )
                life_rows.append((cat_key.replace("_", " ").title(), titles))
        elements.append(Spacer(1, 6))
        elements.append(kv_table(life_rows))

    if recs.follow_up_guidance and recs.follow_up_guidance.available:
        fu = recs.follow_up_guidance
        fu_rows: list[tuple[str, object]] = [
            (
                "Follow-up Guidance",
                f"Interval: {fu.follow_up_interval} | Urgency: {fu.urgency_classification} "
                "| Clinician Approved: No",
            )
        ]
        for pt in (fu.guidance_points or [])[:3]:
            fu_rows.append((pt.get("title", "Follow-up"), pt.get("description", "")))
        elements.append(Spacer(1, 6))
        elements.append(kv_table(fu_rows))

    elements.append(Paragraph("6. Previous Assessment History Context", section_style))
    prior = [d for d in previous_dates if d != detail.assessment_date]
    if prior:
        dates_text = ", ".join(_fmt_dt(d) for d in prior[:10])
        elements.append(
            _p(
                f"Total recorded assessments for patient: {len(previous_dates)}. "
                f"Other recorded dates: {dates_text}.",
                body_style,
            )
        )
    else:
        elements.append(
            _p(
                f"Total recorded assessments for patient: {len(previous_dates)}. "
                "No other historical assessments on file.",
                body_style,
            )
        )

    elements.append(Spacer(1, 14))
    disclaimer_box = Table(
        [[_p(f"Medical Disclaimer: {MANDATORY_PDF_DISCLAIMER}", disclaimer_style)]],
        colWidths=[7.2 * inch],
    )
    disclaimer_box.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#fef2f2")),
                ("BOX", (0, 0), (-1, -1), 0.75, colors.HexColor("#dc2626")),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
            ]
        )
    )
    elements.append(disclaimer_box)

    doc.build(elements)
    return buffer.getvalue()
