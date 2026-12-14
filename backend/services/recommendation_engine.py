"""
MedAssist AI - Module 5: Rule-Based Treatment Recommendation Engine.

Combines Module 3 (Disease Prediction) and Module 4 (Risk & Emergency Assessment)
signals with the verified `RecommendationKnowledgeBase` and Member 1-4 domain
services to produce structured, risk-aware, non-diagnostic recommendations.

Never generates random recommendations, prescriptions, or medication dosages.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy.orm import Session

from backend.app.modules.recommendation.lifestyle_advice import (
    generate_lifestyle_advice,
)
from backend.database.models import RecommendationKnowledgeBase, User
from backend.services.recommendation_knowledge_base import (
    UNCERTAIN_CONDITION_MARKERS,
    ensure_recommendation_kb_seeded,
    normalize_condition_name,
    query_active_kb_entries,
)
from module5.follow_up_guidance.backend.services.follow_up_service import (
    generate_follow_up_guidance,
)
from module5.healthcare_recommendations.backend.services.healthcare_service import (
    generate_healthcare_recommendations,
)
from module5.preventive_care_suggestions.backend.schemas.preventive_care_schema import (
    PreventiveCareGenerateRequest,
)
from module5.preventive_care_suggestions.backend.services.preventive_care_service import (
    generate_preventive_care,
)


STANDARD_MEDICAL_DISCLAIMER = (
    "These recommendations provide preliminary healthcare guidance for educational "
    "purposes only and do not replace professional medical evaluation, diagnosis, "
    "or treatment."
)

HIGH_RISK_WARNING = (
    "High risk or urgent warning indicators were identified. Automated recommendations "
    "are not sufficient—please seek prompt professional medical evaluation immediately."
)

UNCERTAIN_PREDICTION_NOTICE = (
    "The prediction result is uncertain or unconfirmed and must not be treated as a "
    "confirmed diagnosis. Please consult a qualified healthcare professional for evaluation."
)

LOW_CONFIDENCE_TOKENS = (
    "low",
    "uncertain",
    "unknown",
    "unvalidated",
    "inconclusive",
    "insufficient",
)


@dataclass
class EngineAssessmentContext:
    """Normalized Module 3 + Module 4 input structure for the rule engine."""

    assessment_id: Optional[int]
    risk_assessment_id: Optional[int] = None
    age: Optional[int] = None
    gender: Optional[str] = None
    symptoms: List[str] = field(default_factory=list)
    duration_days: Optional[int] = None
    blood_pressure: Optional[str] = None
    cholesterol_level: Optional[str] = None

    # Module 3 signals
    predicted_condition: Optional[str] = None
    prediction_confidence: Optional[str] = None
    confidence_score: Optional[float] = None
    prediction_outcome: Optional[str] = None
    top_predictions: List[Dict[str, Any]] = field(default_factory=list)

    # Module 4 signals
    risk_level: str = "Low"
    risk_score: Optional[float] = None
    severity_level: Optional[str] = None
    emergency_detected: bool = False
    emergency_level: Optional[str] = None
    matched_emergency_symptoms: List[str] = field(default_factory=list)


def _normalize_risk_level(
    raw_risk: Optional[str],
    severity_level: Optional[str],
    emergency_detected: bool,
    emergency_level: Optional[str],
) -> str:
    """Resolve canonical risk level ('Low', 'Moderate', 'High') from Module 4."""
    if emergency_detected or (emergency_level or "").strip().lower() in {
        "urgent",
        "critical",
        "emergency",
        "high",
    }:
        return "High"

    risk_text = (raw_risk or "").strip().lower()
    if risk_text in {"high", "severe", "critical", "very high"}:
        return "High"
    if risk_text in {"moderate", "medium"}:
        return "Moderate"
    if risk_text in {"low", "minimal", "mild"}:
        return "Low"

    severity_text = (severity_level or "").strip().lower()
    if severity_text in {"severe", "high", "critical"}:
        return "High"
    if severity_text in {"moderate", "medium"}:
        return "Moderate"
    return "Low"


def _evaluate_prediction_uncertainty(
    predicted_condition: Optional[str],
    canonical_condition: Optional[str],
    prediction_confidence: Optional[str],
    confidence_score: Optional[float],
    prediction_outcome: Optional[str],
) -> Tuple[bool, Optional[str]]:
    """Determine if Module 3 prediction must be flagged as uncertain."""
    raw_lower = (predicted_condition or "").strip().lower()
    outcome_lower = (prediction_outcome or "").strip().lower()
    conf_lower = (prediction_confidence or "").strip().lower()

    if raw_lower in UNCERTAIN_CONDITION_MARKERS:
        return True, UNCERTAIN_PREDICTION_NOTICE

    if outcome_lower in {"positive", "negative", "unknown", "uncertain"} and not canonical_condition:
        return True, UNCERTAIN_PREDICTION_NOTICE

    if canonical_condition is None:
        return True, (
            f"No verified condition-specific guidance is mapped for '{predicted_condition}'. "
            + UNCERTAIN_PREDICTION_NOTICE
        )

    if confidence_score is not None and confidence_score < 0.40:
        return True, UNCERTAIN_PREDICTION_NOTICE

    # Note: expanded_predict returns strings like "Low Experimental Model Score" or
    # "Moderate Experimental Model Score"; treat explicit "low" / "uncertain" as uncertain.
    if conf_lower and any(token in conf_lower for token in LOW_CONFIDENCE_TOKENS):
        return True, UNCERTAIN_PREDICTION_NOTICE

    return False, None


def _kb_row_to_item(row: RecommendationKnowledgeBase, extra: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    item: Dict[str, Any] = {
        "recommendation_id": row.recommendation_id,
        "condition_name": row.condition_name,
        "recommendation_type": row.recommendation_type,
        "title": f"{row.condition_name} Guidance",
        "recommendation_text": row.recommendation_text,
        "relevance_reason": row.relevance_reason,
        "source": row.source,
        "is_active": bool(row.is_active),
    }
    if extra:
        item.update(extra)
    return item


def _dedupe_items(items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    seen = set()
    unique: List[Dict[str, Any]] = []
    for item in items:
        key = str(item.get("recommendation_text") or "").strip().lower()
        if key and key not in seen:
            seen.add(key)
            unique.append(item)
    return unique


def run_recommendation_engine(
    db: Session,
    user: User,
    ctx: EngineAssessmentContext,
) -> Dict[str, Any]:
    """
    Execute the rule-based Module 5 recommendation engine.

    Returns a complete payload containing:
    - Module 6 / Section 8 structured contract (`assessment_id`, `prediction`,
      `risk_assessment`, `recommendations`, `medical_disclaimer`, `generated_at`)
    - Backward-compatible detailed sub-module blocks (`healthcare_recommendations`,
      `preventive_care`, `lifestyle_advice`, `follow_up_guidance`)
    - `selected_kb_records`: list of (recommendation_id, recommendation_type) for DB persistence.
    """
    ensure_recommendation_kb_seeded(db)

    canonical_condition = normalize_condition_name(ctx.predicted_condition)
    risk_level = _normalize_risk_level(
        ctx.risk_level,
        ctx.severity_level,
        ctx.emergency_detected,
        ctx.emergency_level,
    )
    is_uncertain, uncertainty_notice = _evaluate_prediction_uncertainty(
        ctx.predicted_condition,
        canonical_condition,
        ctx.prediction_confidence,
        ctx.confidence_score,
        ctx.prediction_outcome,
    )
    is_high_risk_or_emergency = risk_level == "High" or bool(ctx.emergency_detected)

    # Build unified assessment dict for Member 1, 3, and 4 domain services
    service_input: Dict[str, Any] = {
        "assessment_id": ctx.assessment_id,
        "age": ctx.age,
        "gender": ctx.gender,
        "symptoms": ctx.symptoms,
        "duration_days": ctx.duration_days,
        "blood_pressure": ctx.blood_pressure,
        "cholesterol_level": ctx.cholesterol_level,
        "predicted_disease": ctx.predicted_condition,
        "predicted_condition": ctx.predicted_condition,
        "prediction_outcome": ctx.prediction_outcome,
        "confidence_tier": ctx.prediction_confidence,
        "top_predictions": ctx.top_predictions,
        "risk_category": risk_level,
        "risk_level": risk_level,
        "risk_score": ctx.risk_score,
        "severity_level": ctx.severity_level or risk_level,
        "emergency_detected": ctx.emergency_detected,
        "emergency_level": ctx.emergency_level,
        "matched_emergency_symptoms": ctx.matched_emergency_symptoms,
    }

    selected_kb_links: List[Tuple[int, str]] = []

    def _track_kb_rows(rows: List[RecommendationKnowledgeBase]) -> None:
        for row in rows:
            selected_kb_links.append((row.recommendation_id, row.recommendation_type))

    # ------------------------------------------------------------------
    # A. HEALTHCARE RECOMMENDATIONS
    # ------------------------------------------------------------------
    healthcare_raw = generate_healthcare_recommendations(service_input)
    if is_high_risk_or_emergency:
        kb_healthcare_rows = query_active_kb_entries(
            db,
            "healthcare",
            [canonical_condition] if (canonical_condition and not is_uncertain) else [],
            include_general_fallback=True,
        )
        _track_kb_rows(kb_healthcare_rows[:2])
        healthcare_items: List[Dict[str, Any]] = [
            {
                "recommendation_id": None,
                "condition_name": canonical_condition or "Urgent Evaluation",
                "recommendation_type": "healthcare",
                "title": "Prioritize Prompt Professional Evaluation",
                "recommendation_text": HIGH_RISK_WARNING,
                "relevance_reason": "High-risk or emergency assessment indicators detected.",
                "source": "WHO - Emergency & Urgent Care Triage Principles; MedAssist Safety Protocol",
                "priority": "urgent",
            }
        ]
        # Keep condition-specific urgent context only if non-obscuring
        for row in kb_healthcare_rows[:1]:
            healthcare_items.append(_kb_row_to_item(row, {"priority": "high"}))
    else:
        condition_lookup = [canonical_condition] if (canonical_condition and not is_uncertain) else []
        kb_healthcare_rows = query_active_kb_entries(
            db,
            "healthcare",
            condition_lookup,
            include_general_fallback=True,
        )
        _track_kb_rows(kb_healthcare_rows)
        healthcare_items = [_kb_row_to_item(row) for row in kb_healthcare_rows]

        # Supplement with Member 1's condition-specific guidance when not uncertain
        if not is_uncertain:
            for item in healthcare_raw.get("recommendations", []):
                healthcare_items.append({
                    "recommendation_id": None,
                    "condition_name": item.get("condition_name") or canonical_condition or "General",
                    "recommendation_type": "healthcare",
                    "title": item.get("title") or "Healthcare Guidance",
                    "recommendation_text": item.get("recommendation_text") or "",
                    "relevance_reason": item.get("relevance_reason") or "",
                    "source": item.get("source") or "NHS / Public Health Guidance",
                    "source_url": item.get("source_url"),
                })

        if risk_level == "Moderate":
            healthcare_items.insert(
                0,
                {
                    "recommendation_id": None,
                    "condition_name": canonical_condition or "General",
                    "recommendation_type": "healthcare",
                    "title": "Regular Symptom Monitoring & Clinician Review",
                    "recommendation_text": (
                        "Monitor your symptoms regularly and arrange a timely consultation "
                        "with a healthcare professional to review your moderate-risk assessment."
                    ),
                    "relevance_reason": "Moderate risk category emphasizes active monitoring and clinical review.",
                    "source": "CDC - Clinical Preventive & Follow-up Care; NHS",
                    "priority": "moderate",
                },
            )

        if is_uncertain:
            healthcare_items.insert(
                0,
                {
                    "recommendation_id": None,
                    "condition_name": "Uncertain Prediction",
                    "recommendation_type": "healthcare",
                    "title": "Professional Evaluation Recommended",
                    "recommendation_text": UNCERTAIN_PREDICTION_NOTICE,
                    "relevance_reason": "Low-confidence, unmapped, or unconfirmed disease prediction.",
                    "source": "WHO - Digital Health Decision Support Caution; MedAssist Safety Protocol",
                    "priority": "caution",
                },
            )

    healthcare_items = _dedupe_items(healthcare_items)

    # ------------------------------------------------------------------
    # B. PREVENTIVE CARE SUGGESTIONS
    # ------------------------------------------------------------------
    preventive_payload = PreventiveCareGenerateRequest(
        assessment_id=ctx.assessment_id,
        predicted_disease=(None if is_uncertain else ctx.predicted_condition),
        prediction_outcome=ctx.prediction_outcome,
        confidence_tier=ctx.prediction_confidence,
        top_predictions=[] if is_uncertain else ctx.top_predictions,
        symptoms=ctx.symptoms,
        age=ctx.age,
        gender=ctx.gender,
        blood_pressure=ctx.blood_pressure,
        cholesterol_level=ctx.cholesterol_level,
        duration_days=ctx.duration_days,
        emergency_detected=ctx.emergency_detected,
        emergency_level=ctx.emergency_level,
        matched_emergency_symptoms=ctx.matched_emergency_symptoms,
    )
    preventive_resp = generate_preventive_care(
        db=db,
        user=user,
        payload=preventive_payload,
    )
    preventive_dict = preventive_resp.model_dump()
    preventive_items: List[Dict[str, Any]] = []
    for sug in preventive_dict.get("suggestions", []):
        rec_id = sug.get("recommendation_id")
        if rec_id is not None:
            selected_kb_links.append((int(rec_id), "preventive_care"))
        preventive_items.append({
            "recommendation_id": rec_id,
            "condition_name": sug.get("condition_name") or "General",
            "recommendation_type": "preventive_care",
            "title": f"Preventive Care: {sug.get('condition_name') or 'General'}",
            "recommendation_text": sug.get("recommendation_text") or "",
            "relevance_reason": sug.get("relevance_reason") or "",
            "source": sug.get("source") or "WHO / CDC Public Health Guidance",
        })

    if not preventive_items and not ctx.emergency_detected:
        fallback_prev = query_active_kb_entries(
            db,
            "preventive_care",
            ["General Health Prevention"],
            include_general_fallback=False,
        )
        _track_kb_rows(fallback_prev)
        preventive_items = [_kb_row_to_item(row) for row in fallback_prev]

    preventive_items = _dedupe_items(preventive_items)

    # ------------------------------------------------------------------
    # C. LIFESTYLE ADVICE (Diet, Physical Activity, Sleep, General Wellness)
    # ------------------------------------------------------------------
    lifestyle_map = {
        "diet": ("lifestyle_diet", "diet_nutrition"),
        "physical_activity": ("lifestyle_physical_activity", "physical_activity"),
        "sleep": ("lifestyle_sleep", "sleep_rest"),
        "general_wellness": ("lifestyle_general_wellness", "general_wellness"),
    }

    if is_high_risk_or_emergency:
        lifestyle_structured = {
            "diet": [],
            "physical_activity": [],
            "sleep": [],
            "general_wellness": [],
        }
        lifestyle_compat = {
            "component": "lifestyle_advice",
            "assessment_id": ctx.assessment_id,
            "categories": {},
            "safety_notice": HIGH_RISK_WARNING,
            "limitations": (
                "Routine lifestyle suggestions are intentionally withheld on high-risk or "
                "emergency assessments so urgent medical warnings remain clear."
            ),
            "metadata": {
                "emergency_priority": bool(ctx.emergency_detected),
                "risk_level": risk_level,
                "validation_status": "suppressed_due_to_high_risk_or_emergency",
            },
        }
    else:
        lifestyle_raw = generate_lifestyle_advice(service_input)
        raw_categories = lifestyle_raw.get("categories") or {}
        lifestyle_structured = {}
        compat_categories: Dict[str, List[Dict[str, Any]]] = {}

        cond_lookup = [canonical_condition] if (canonical_condition and not is_uncertain) else []
        for out_key, (kb_type, member3_key) in lifestyle_map.items():
            kb_rows = query_active_kb_entries(
                db,
                kb_type,
                cond_lookup,
                include_general_fallback=True,
            )
            _track_kb_rows(kb_rows)
            items_for_cat = [_kb_row_to_item(row) for row in kb_rows]

            for m3_item in raw_categories.get(member3_key, []):
                items_for_cat.append({
                    "recommendation_id": None,
                    "condition_name": canonical_condition or "General",
                    "recommendation_type": kb_type,
                    "title": m3_item.get("title") or "Lifestyle Guidance",
                    "recommendation_text": m3_item.get("advice") or "",
                    "relevance_reason": m3_item.get("reason") or "",
                    "source": "MedAssist General Wellness Knowledge Base (WHO / CDC aligned)",
                })

            deduped = _dedupe_items(items_for_cat)
            lifestyle_structured[out_key] = deduped
            compat_categories[member3_key] = deduped

        lifestyle_compat = {
            **lifestyle_raw,
            "categories": compat_categories,
        }

    # ------------------------------------------------------------------
    # D. FOLLOW-UP GUIDANCE
    # ------------------------------------------------------------------
    follow_up_raw = generate_follow_up_guidance(service_input)
    kb_follow_up_targets: List[str] = []
    if is_high_risk_or_emergency:
        kb_follow_up_targets.append("High Risk")
    elif risk_level == "Moderate":
        kb_follow_up_targets.append("Moderate Risk")
    if is_uncertain:
        kb_follow_up_targets.append("Uncertain")

    kb_follow_up_rows = query_active_kb_entries(
        db,
        "follow_up",
        kb_follow_up_targets,
        include_general_fallback=True,
    )
    _track_kb_rows(kb_follow_up_rows)

    follow_up_items: List[Dict[str, Any]] = [
        _kb_row_to_item(
            row,
            {
                "timeframe": (
                    "Immediately"
                    if row.condition_name == "High Risk"
                    else "Promptly / Schedule Review"
                    if row.condition_name in {"Moderate Risk", "Uncertain"}
                    else "Monitor daily; consult if persistent or worsening"
                ),
            },
        )
        for row in kb_follow_up_rows
    ]

    for fu in follow_up_raw.get("recommendations", []):
        follow_up_items.append({
            "recommendation_id": None,
            "condition_name": canonical_condition or risk_level,
            "recommendation_type": "follow_up",
            "title": str(fu.get("category") or "Follow-up").replace("_", " ").title(),
            "recommendation_text": fu.get("recommendation") or "",
            "timeframe": fu.get("timeframe") or follow_up_raw.get("follow_up_timeframe"),
            "relevance_reason": fu.get("reason") or "",
            "source": "MedAssist Follow-up Guidance Protocol (NHS / CDC aligned)",
        })

    follow_up_items = _dedupe_items(follow_up_items)

    generated_at = datetime.now(timezone.utc)

    # Deduplicate tracked KB links while preserving order
    unique_kb_links: List[Tuple[int, str]] = []
    seen_rec_ids = set()
    for rec_id, rec_type in selected_kb_links:
        if rec_id not in seen_rec_ids:
            seen_rec_ids.add(rec_id)
            unique_kb_links.append((rec_id, rec_type))

    # Build backward-compatible healthcare block for PatientResults.jsx & Module 6
    healthcare_compat = {
        **healthcare_raw,
        "status": (
            "emergency_priority"
            if is_high_risk_or_emergency
            else "uncertain"
            if is_uncertain
            else healthcare_raw.get("status", "condition_matched")
        ),
        "identified_condition": None if is_uncertain else (canonical_condition or ctx.predicted_condition),
        "prediction_uncertain": is_uncertain,
        "uncertainty_notice": uncertainty_notice,
        "emergency_priority": is_high_risk_or_emergency,
        "emergency_warning": HIGH_RISK_WARNING if is_high_risk_or_emergency else None,
        "recommendations": healthcare_items,
    }

    return {
        "assessment_id": ctx.assessment_id,
        "risk_assessment_id": ctx.risk_assessment_id,
        "generated_at": generated_at,
        "prediction": {
            "condition": ctx.predicted_condition or "Not available",
            "canonical_condition": None if is_uncertain else canonical_condition,
            "confidence": ctx.prediction_confidence,
            "confidence_score": ctx.confidence_score,
            "is_confirmed": False,  # Educational decision-support never confirms diagnosis
            "is_uncertain": is_uncertain,
            "uncertainty_notice": uncertainty_notice,
            "top_predictions": ctx.top_predictions,
            "symptoms": ctx.symptoms,
        },
        "risk_assessment": {
            "risk_level": risk_level,
            "risk_category": risk_level,
            "risk_score": ctx.risk_score,
            "severity_level": ctx.severity_level,
            "emergency_detected": bool(ctx.emergency_detected),
            "emergency_level": ctx.emergency_level,
            "matched_emergency_symptoms": ctx.matched_emergency_symptoms,
            "high_risk_warning": HIGH_RISK_WARNING if is_high_risk_or_emergency else None,
        },
        "recommendations": {
            "healthcare": healthcare_items,
            "preventive_care": preventive_items,
            "lifestyle": lifestyle_structured,
            "follow_up": follow_up_items,
        },
        "follow_up_summary": {
            "follow_up_required": True,
            "timeframe": (
                "Seek urgent professional medical evaluation immediately."
                if is_high_risk_or_emergency
                else follow_up_raw.get("follow_up_timeframe")
            ),
            "priority": (
                "urgent"
                if is_high_risk_or_emergency
                else "moderate"
                if risk_level == "Moderate"
                else "routine"
            ),
        },
        "medical_disclaimer": STANDARD_MEDICAL_DISCLAIMER,
        # Backward-compatible fields consumed by PatientResults.jsx & Module 6 health_reports.py
        "message": "Module 5 recommendation generation completed",
        "healthcare_recommendations": healthcare_compat,
        "preventive_care": preventive_dict,
        "lifestyle_advice": lifestyle_compat,
        "follow_up_guidance": {
            **follow_up_raw,
            "recommendations": follow_up_items,
        },
        "_selected_kb_links": unique_kb_links,
    }
