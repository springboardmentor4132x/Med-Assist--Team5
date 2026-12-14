"""
MedAssist AI - Module 5: Unified Medical Recommendation Knowledge Base.

Manages idempotent seeding and querying of active, source-referenced guidance
in `RecommendationKnowledgeBase` across all Module 5 categories:
- healthcare
- preventive_care (delegates seed rules to Member 2's preventive care module)
- lifestyle_diet
- lifestyle_physical_activity
- lifestyle_sleep
- lifestyle_general_wellness
- follow_up

Medical Safety:
- No prescriptions, no medication dosages, no guaranteed cure claims.
- Every rule carries an identifiable public-health source (WHO, CDC, NHS, AHA,
  NIDDK, GINA, NIH/MedlinePlus).
- Unmapped or uncertain conditions fall back safely to general guidance and
  recommend professional medical evaluation.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from sqlalchemy.orm import Session

from backend.database.models import RecommendationKnowledgeBase
from module5.preventive_care_suggestions.backend.services.preventive_care_service import (
    ensure_knowledge_base_seeded as ensure_preventive_kb_seeded,
)


@dataclass(frozen=True)
class KnowledgeBaseSeed:
    """Single source-verified entry for RecommendationKnowledgeBase."""

    condition_name: str
    recommendation_type: str
    recommendation_text: str
    relevance_reason: str
    source: str
    is_active: bool = True


# Canonical condition mapping for Module 3 predictions & aliases.
CONDITION_CANONICAL_MAP: Dict[str, str] = {
    "hypertension": "Hypertension",
    "high blood pressure": "Hypertension",
    "coronary artery disease": "Coronary Artery Disease",
    "heart disease": "Coronary Artery Disease",
    "diabetes mellitus": "Diabetes Mellitus",
    "diabetes": "Diabetes Mellitus",
    "type 2 diabetes": "Diabetes Mellitus",
    "type 1 diabetes": "Diabetes Mellitus",
    "asthma": "Asthma",
    "bronchial asthma": "Asthma",
    "chronic obstructive pulmonary disease (copd)": "COPD",
    "copd": "COPD",
    "influenza": "Respiratory Infection",
    "flu": "Respiratory Infection",
    "common cold": "Respiratory Infection",
    "covid-19 / acute respiratory syndrome": "Respiratory Infection",
    "covid-19": "Respiratory Infection",
    "bronchitis": "Respiratory Infection",
    "streptococcal pharyngitis": "Respiratory Infection",
    "sinusitis": "Respiratory Infection",
    "pneumonia": "Pneumonia",
    "allergic rhinitis": "Allergic Rhinitis",
    "dengue fever": "Dengue",
    "dengue": "Dengue",
    "malaria": "Malaria",
    "gastroenteritis": "Gastroenteritis",
    "typhoid fever": "Typhoid",
    "typhoid": "Typhoid",
    "urinary tract infection (uti)": "Urinary Tract Infection",
    "uti": "Urinary Tract Infection",
    "migraine": "Migraine",
    "tension headache": "Migraine",
    "anemia": "Anemia",
    "iron deficiency anemia": "Anemia",
    "osteoporosis": "Osteoporosis",
    "osteoarthritis": "Osteoarthritis",
    "rheumatoid arthritis": "Osteoarthritis",
    "infectious mononucleosis": "Viral Systemic Infection",
    "acute hiv infection": "Viral Systemic Infection",
    "other viral or bacterial infections": "Viral Systemic Infection",
    "meningitis": "Urgent Neurological Evaluation",
    "tuberculosis": "Respiratory Infection",
    "hypothyroidism": "Thyroid Disorder",
    "hyperthyroidism": "Thyroid Disorder",
    "chronic kidney disease": "Chronic Kidney Disease",
    "gastroesophageal reflux disease (gerd)": "Gastrointestinal Care",
    "peptic ulcer disease": "Gastrointestinal Care",
    "hepatitis": "Liver Health Evaluation",
}

UNCERTAIN_CONDITION_MARKERS = {
    "",
    "unknown",
    "uncertain",
    "other",
    "positive",
    "negative",
    "not detected",
    "no prediction",
    "none",
}


def normalize_condition_name(raw_condition: Optional[str]) -> Optional[str]:
    """Return canonical KB condition name if verified and mapped, else None."""
    if not isinstance(raw_condition, str):
        return None
    cleaned = " ".join(raw_condition.strip().lower().replace("_", " ").split())
    if not cleaned or cleaned in UNCERTAIN_CONDITION_MARKERS:
        return None
    return CONDITION_CANONICAL_MAP.get(cleaned)


KNOWLEDGE_BASE_SEEDS: Tuple[KnowledgeBaseSeed, ...] = (
    # =========================================================================
    # A. HEALTHCARE RECOMMENDATIONS
    # =========================================================================
    KnowledgeBaseSeed(
        condition_name="Hypertension",
        recommendation_type="healthcare",
        recommendation_text=(
            "Arrange a healthcare professional review to confirm blood pressure readings "
            "using standardized cuff measurements and evaluate overall cardiovascular risk."
        ),
        relevance_reason="Elevated blood pressure requires clinical confirmation and monitoring.",
        source="WHO - Hypertension Fact Sheet; NHS - High Blood Pressure",
    ),
    KnowledgeBaseSeed(
        condition_name="Coronary Artery Disease",
        recommendation_type="healthcare",
        recommendation_text=(
            "Schedule a medical evaluation to review cardiovascular symptoms, blood pressure, "
            "lipid profile, and existing heart care plans with a qualified clinician."
        ),
        relevance_reason="Cardiovascular symptoms and history require clinical evaluation.",
        source="NHS - Coronary Heart Disease; CDC - Heart Disease",
    ),
    KnowledgeBaseSeed(
        condition_name="Diabetes Mellitus",
        recommendation_type="healthcare",
        recommendation_text=(
            "Consult a healthcare professional for blood glucose and HbA1c evaluation, "
            "and discuss a structured monitoring plan tailored to your health status."
        ),
        relevance_reason="Metabolic symptoms require laboratory confirmation and clinician guidance.",
        source="CDC - Managing Diabetes; NIDDK",
    ),
    KnowledgeBaseSeed(
        condition_name="Asthma",
        recommendation_type="healthcare",
        recommendation_text=(
            "Review breathing symptoms, potential triggers, and an individualized asthma "
            "action plan with a healthcare professional."
        ),
        relevance_reason="Airway symptoms require clinical assessment and trigger review.",
        source="CDC - Asthma Management; Global Initiative for Asthma (GINA)",
    ),
    KnowledgeBaseSeed(
        condition_name="COPD",
        recommendation_type="healthcare",
        recommendation_text=(
            "Consult a healthcare provider for lung function assessment and review of "
            "persistent cough, breathlessness, or sputum changes."
        ),
        relevance_reason="Chronic lower airway symptoms require medical supervision.",
        source="WHO - Chronic Obstructive Pulmonary Disease (COPD); CDC",
    ),
    KnowledgeBaseSeed(
        condition_name="Respiratory Infection",
        recommendation_type="healthcare",
        recommendation_text=(
            "Rest, maintain adequate oral fluid intake, and monitor temperature and breathing "
            "comfort while seeking clinical advice if symptoms worsen or persist."
        ),
        relevance_reason="Supportive care and symptom monitoring guide timely evaluation.",
        source="CDC - Respiratory Illnesses; NHS - Common Cold and Flu",
    ),
    KnowledgeBaseSeed(
        condition_name="Pneumonia",
        recommendation_type="healthcare",
        recommendation_text=(
            "Seek prompt clinical evaluation for chest examination and oxygen assessment, "
            "and closely monitor fever, cough, and breathing effort."
        ),
        relevance_reason="Lower respiratory infections require timely medical assessment.",
        source="WHO - Pneumonia Fact Sheet; NHS - Pneumonia",
    ),
    KnowledgeBaseSeed(
        condition_name="Allergic Rhinitis",
        recommendation_type="healthcare",
        recommendation_text=(
            "Track potential allergen exposures alongside nasal or respiratory symptoms "
            "and discuss safe management options with a healthcare provider or pharmacist."
        ),
        relevance_reason="Identifying symptom triggers supports appropriate clinical guidance.",
        source="NHS - Allergic Rhinitis; MedlinePlus / NIH",
    ),
    KnowledgeBaseSeed(
        condition_name="Dengue",
        recommendation_type="healthcare",
        recommendation_text=(
            "Seek prompt medical evaluation for fever management and diagnostic testing, "
            "stay well hydrated, and watch closely for warning signs such as severe abdominal pain or bleeding."
        ),
        relevance_reason="Febrile vector-borne illness requires medical monitoring for warning signs.",
        source="WHO - Dengue and Severe Dengue; CDC - Dengue",
    ),
    KnowledgeBaseSeed(
        condition_name="Malaria",
        recommendation_type="healthcare",
        recommendation_text=(
            "Arrange urgent medical evaluation and laboratory testing when fever and chills "
            "raise concern for malaria; early clinical care is essential."
        ),
        relevance_reason="Suspected malaria requires timely diagnostic confirmation and care.",
        source="WHO - Malaria Fact Sheet; CDC - Malaria",
    ),
    KnowledgeBaseSeed(
        condition_name="Gastroenteritis",
        recommendation_type="healthcare",
        recommendation_text=(
            "Prioritize steady oral rehydration with water or oral rehydration solution "
            "and seek medical review if unable to keep fluids down or if high fever develops."
        ),
        relevance_reason="Preventing dehydration is central to supportive gastroenteritis care.",
        source="WHO - Diarrhoeal Disease; NHS - Gastroenteritis",
    ),
    KnowledgeBaseSeed(
        condition_name="Typhoid",
        recommendation_type="healthcare",
        recommendation_text=(
            "Consult a healthcare professional promptly for diagnostic testing and guided "
            "management of persistent fever and gastrointestinal symptoms."
        ),
        relevance_reason="Prolonged febrile illness requires clinical diagnosis and care.",
        source="WHO - Typhoid Fact Sheet; CDC - Typhoid Fever",
    ),
    KnowledgeBaseSeed(
        condition_name="Urinary Tract Infection",
        recommendation_type="healthcare",
        recommendation_text=(
            "Consult a healthcare professional for urine testing and appropriate clinical "
            "management, and seek prompt care if fever, chills, or flank pain develops."
        ),
        relevance_reason="Urinary symptoms require clinical testing to confirm and guide care.",
        source="NHS - Urinary Tract Infections; CDC - UTI Basics",
    ),
    KnowledgeBaseSeed(
        condition_name="Migraine",
        recommendation_type="healthcare",
        recommendation_text=(
            "Keep a symptom diary recording headache frequency, duration, and potential "
            "triggers to review with a healthcare professional."
        ),
        relevance_reason="Pattern tracking assists clinicians in evaluating recurrent headaches.",
        source="NIH / NINDS - Migraine Information; NHS - Migraine",
    ),
    KnowledgeBaseSeed(
        condition_name="Anemia",
        recommendation_type="healthcare",
        recommendation_text=(
            "Consult a healthcare professional for complete blood count and iron studies "
            "to identify the underlying cause of fatigue or suspected anemia."
        ),
        relevance_reason="Suspected anemia requires blood testing before targeted care.",
        source="WHO - Anaemia Fact Sheet; NHLBI / NIH",
    ),
    KnowledgeBaseSeed(
        condition_name="Osteoporosis",
        recommendation_type="healthcare",
        recommendation_text=(
            "Discuss bone density screening, fall-risk assessment, and appropriate supportive "
            "bone health care with a qualified clinician."
        ),
        relevance_reason="Bone health evaluation relies on clinical risk and density assessment.",
        source="NIH / NIAMS - Osteoporosis Overview; NHS",
    ),
    KnowledgeBaseSeed(
        condition_name="Osteoarthritis",
        recommendation_type="healthcare",
        recommendation_text=(
            "Discuss joint pain, stiffness, and safe mobility support strategies during a "
            "scheduled healthcare consultation."
        ),
        relevance_reason="Joint symptoms benefit from individualized clinical assessment.",
        source="WHO - Osteoarthritis Fact Sheet; CDC - Arthritis",
    ),
    KnowledgeBaseSeed(
        condition_name="Viral Systemic Infection",
        recommendation_type="healthcare",
        recommendation_text=(
            "Arrange a healthcare consultation for appropriate diagnostic evaluation, rest, "
            "hydration, and close monitoring of fever, rash, or swollen lymph nodes."
        ),
        relevance_reason="Systemic viral syndromes require clinical confirmation and monitoring.",
        source="CDC - Infectious Diseases Guidance; NHS",
    ),
    KnowledgeBaseSeed(
        condition_name="Urgent Neurological Evaluation",
        recommendation_type="healthcare",
        recommendation_text=(
            "Seek immediate medical evaluation when fever, severe headache, or neck stiffness "
            "are present, as urgent clinical assessment is essential."
        ),
        relevance_reason="Neurological warning symptoms require urgent professional assessment.",
        source="WHO - Meningitis Fact Sheet; CDC",
    ),
    KnowledgeBaseSeed(
        condition_name="Thyroid Disorder",
        recommendation_type="healthcare",
        recommendation_text=(
            "Consult a healthcare professional for thyroid function blood tests to evaluate "
            "persistent fatigue, weight changes, or heart-rate changes."
        ),
        relevance_reason="Thyroid conditions require laboratory testing for evaluation.",
        source="NIDDK / NIH - Thyroid Disease; NHS",
    ),
    KnowledgeBaseSeed(
        condition_name="Chronic Kidney Disease",
        recommendation_type="healthcare",
        recommendation_text=(
            "Discuss kidney function testing, blood pressure tracking, and routine medical "
            "monitoring with a qualified healthcare professional."
        ),
        relevance_reason="Kidney health requires laboratory monitoring and medical supervision.",
        source="NIDDK / NIH - Chronic Kidney Disease; CDC",
    ),
    KnowledgeBaseSeed(
        condition_name="Gastrointestinal Care",
        recommendation_type="healthcare",
        recommendation_text=(
            "Consult a healthcare professional to evaluate persistent abdominal discomfort, "
            "reflux, or appetite changes and discuss safe diagnostic options."
        ),
        relevance_reason="Ongoing gastrointestinal symptoms warrant clinical review.",
        source="NIDDK / NIH - Digestive Diseases; NHS",
    ),
    KnowledgeBaseSeed(
        condition_name="Liver Health Evaluation",
        recommendation_type="healthcare",
        recommendation_text=(
            "Seek prompt clinical evaluation and laboratory liver function testing for "
            "persistent fatigue, abdominal discomfort, or nausea."
        ),
        relevance_reason="Suspected hepatic conditions require medical laboratory evaluation.",
        source="WHO - Hepatitis Fact Sheet; CDC",
    ),
    KnowledgeBaseSeed(
        condition_name="General",
        recommendation_type="healthcare",
        recommendation_text=(
            "Keep a clear log of your symptoms, their onset, duration, and any changes so "
            "you can share accurate details during a healthcare consultation."
        ),
        relevance_reason="Structured symptom tracking supports safe clinical evaluation.",
        source="CDC - Preparing for a Medical Appointment; NHS",
    ),
    KnowledgeBaseSeed(
        condition_name="General",
        recommendation_type="healthcare",
        recommendation_text=(
            "Maintain adequate hydration and rest while monitoring whether symptoms stay "
            "stable, improve, or require timely professional evaluation."
        ),
        relevance_reason="General supportive care and observation apply across preliminary assessments.",
        source="NHS - Self-Care and Symptom Monitoring; WHO",
    ),

    # =========================================================================
    # C. LIFESTYLE ADVICE (Diet, Physical Activity, Sleep, General Wellness)
    # =========================================================================
    KnowledgeBaseSeed(
        condition_name="Hypertension",
        recommendation_type="lifestyle_diet",
        recommendation_text=(
            "Choose a balanced DASH-style eating pattern emphasizing vegetables, fruits, "
            "whole grains, and lower-sodium foods while limiting heavily processed snacks."
        ),
        relevance_reason="Lower sodium and potassium-rich whole foods support healthy blood pressure.",
        source="AHA - DASH Eating Plan; WHO - Sodium Reduction",
    ),
    KnowledgeBaseSeed(
        condition_name="Diabetes Mellitus",
        recommendation_type="lifestyle_diet",
        recommendation_text=(
            "Space balanced meals evenly through the day with high-fiber vegetables, lean "
            "proteins, and whole grains while limiting sugary drinks and refined starches."
        ),
        relevance_reason="Steady carbohydrate quality and meal spacing support blood sugar stability.",
        source="CDC - Diabetes Meal Planning; NIDDK",
    ),
    KnowledgeBaseSeed(
        condition_name="Gastroenteritis",
        recommendation_type="lifestyle_diet",
        recommendation_text=(
            "Take small, frequent sips of water or oral rehydration solution and reintroduce "
            "bland, easy-to-digest foods gradually as nausea settles."
        ),
        relevance_reason="Gentle hydration and bland foods help avoid stomach irritation.",
        source="NHS - Gastroenteritis Diet & Hydration; WHO",
    ),
    KnowledgeBaseSeed(
        condition_name="Anemia",
        recommendation_type="lifestyle_diet",
        recommendation_text=(
            "Include iron-rich foods such as legumes, leafy greens, fortified grains, or lean "
            "meats alongside vitamin C sources like citrus to support dietary iron absorption."
        ),
        relevance_reason="Balanced iron and vitamin C intake supports nutritional iron status.",
        source="WHO - Iron Deficiency Guidance; NHLBI / NIH",
    ),
    KnowledgeBaseSeed(
        condition_name="General",
        recommendation_type="lifestyle_diet",
        recommendation_text=(
            "Eat balanced meals with fruits, vegetables, whole grains, and lean protein, and "
            "drink water regularly throughout the day unless fluid intake is restricted by a clinician."
        ),
        relevance_reason="Balanced nutrition and hydration support overall recovery and resilience.",
        source="WHO - Healthy Diet Fact Sheet; CDC - Nutrition",
    ),
    KnowledgeBaseSeed(
        condition_name="General",
        recommendation_type="lifestyle_physical_activity",
        recommendation_text=(
            "Engage in gentle, comfortable movement such as short walks or light stretching "
            "only if you feel well enough; pause and rest whenever fever, dizziness, or breathlessness occurs."
        ),
        relevance_reason="Pacing activity to symptom status prevents overexertion during illness.",
        source="WHO - Physical Activity Guidelines; CDC",
    ),
    KnowledgeBaseSeed(
        condition_name="Hypertension",
        recommendation_type="lifestyle_physical_activity",
        recommendation_text=(
            "Once cleared by a clinician and free of acute symptoms, aim for regular "
            "moderate-intensity aerobic activity such as brisk walking."
        ),
        relevance_reason="Regular moderate movement supports cardiovascular and blood pressure health.",
        source="AHA - Physical Activity; WHO",
    ),
    KnowledgeBaseSeed(
        condition_name="General",
        recommendation_type="lifestyle_sleep",
        recommendation_text=(
            "Prioritize 7 to 9 hours of restful sleep on a regular schedule in a quiet, "
            "dark, cool room, and allow extra daytime rest when experiencing active symptoms."
        ),
        relevance_reason="Adequate sleep supports immune recovery and symptom regulation.",
        source="CDC - About Sleep; NHLBI / NIH - Sleep Health",
    ),
    KnowledgeBaseSeed(
        condition_name="General",
        recommendation_type="lifestyle_general_wellness",
        recommendation_text=(
            "Practice steady stress-reduction habits such as slow breathing, avoid tobacco "
            "and excess alcohol, and monitor how daily habits affect your energy and symptoms."
        ),
        relevance_reason="Tobacco avoidance and stress management protect overall recovery.",
        source="WHO - Tobacco & Mental Wellbeing; CDC",
    ),

    # =========================================================================
    # D. FOLLOW-UP GUIDANCE
    # =========================================================================
    KnowledgeBaseSeed(
        condition_name="General",
        recommendation_type="follow_up",
        recommendation_text=(
            "Monitor your symptoms daily (noting severity, fever, and new changes) and "
            "consult a healthcare professional if symptoms persist beyond several days or worsen."
        ),
        relevance_reason="Active monitoring ensures timely medical review if recovery stalls.",
        source="NHS - When to Seek Medical Advice; CDC",
    ),
    KnowledgeBaseSeed(
        condition_name="Moderate Risk",
        recommendation_type="follow_up",
        recommendation_text=(
            "Schedule a timely appointment with a qualified healthcare professional to review "
            "your symptom pattern, risk indicators, and appropriate diagnostic testing."
        ),
        relevance_reason="Moderate risk assessments warrant clinician review rather than self-monitoring alone.",
        source="CDC - Clinical Preventive & Follow-up Care; NHS",
    ),
    KnowledgeBaseSeed(
        condition_name="High Risk",
        recommendation_type="follow_up",
        recommendation_text=(
            "Prioritize prompt professional medical evaluation right away. Automated "
            "recommendations are preliminary educational guidance only and are not sufficient for high-risk assessments."
        ),
        relevance_reason="High risk or emergency indicators require immediate clinical oversight.",
        source="WHO - Emergency & Urgent Care Triage Principles; CDC",
    ),
    KnowledgeBaseSeed(
        condition_name="Uncertain",
        recommendation_type="follow_up",
        recommendation_text=(
            "Because the model prediction is uncertain or unconfirmed, do not treat any "
            "suggested condition as a diagnosis; consult a qualified healthcare professional for evaluation."
        ),
        relevance_reason="Uncertain predictions require human clinical assessment to determine cause.",
        source="WHO - Digital Health Decision Support Caution; MedAssist Safety Protocol",
    ),
)


def ensure_recommendation_kb_seeded(db: Session) -> None:
    """
    Idempotently seed all Module 5 RecommendationKnowledgeBase entries
    (healthcare, preventive_care, lifestyle_*, follow_up) without overwriting
    existing rows or admin is_active overrides.
    """
    ensure_preventive_kb_seeded(db)

    existing_keys = {
        (row.condition_name, row.recommendation_type, row.recommendation_text)
        for row in db.query(
            RecommendationKnowledgeBase.condition_name,
            RecommendationKnowledgeBase.recommendation_type,
            RecommendationKnowledgeBase.recommendation_text,
        ).all()
    }

    to_insert: List[RecommendationKnowledgeBase] = []
    for seed in KNOWLEDGE_BASE_SEEDS:
        key = (seed.condition_name, seed.recommendation_type, seed.recommendation_text)
        if key not in existing_keys:
            existing_keys.add(key)
            to_insert.append(
                RecommendationKnowledgeBase(
                    condition_name=seed.condition_name,
                    recommendation_type=seed.recommendation_type,
                    recommendation_text=seed.recommendation_text,
                    relevance_reason=seed.relevance_reason,
                    source=seed.source,
                    is_active=seed.is_active,
                )
            )

    if to_insert:
        db.add_all(to_insert)
        db.commit()


def query_active_kb_entries(
    db: Session,
    recommendation_type: str,
    condition_names: List[str],
    include_general_fallback: bool = True,
) -> List[RecommendationKnowledgeBase]:
    """
    Retrieve active KB rows matching `recommendation_type` and `condition_names`,
    preserving condition priority order and optionally falling back to 'General'.
    """
    ensure_recommendation_kb_seeded(db)

    lookup_names = [name for name in condition_names if name]
    if include_general_fallback and "General" not in lookup_names:
        lookup_names.append("General")

    rows = (
        db.query(RecommendationKnowledgeBase)
        .filter(
            RecommendationKnowledgeBase.recommendation_type == recommendation_type,
            RecommendationKnowledgeBase.is_active.is_(True),
            RecommendationKnowledgeBase.condition_name.in_(lookup_names),
        )
        .order_by(RecommendationKnowledgeBase.recommendation_id.asc())
        .all()
    )

    by_condition: Dict[str, List[RecommendationKnowledgeBase]] = {}
    for row in rows:
        by_condition.setdefault(row.condition_name, []).append(row)

    ordered: List[RecommendationKnowledgeBase] = []
    seen_ids = set()
    for name in lookup_names:
        for row in by_condition.get(name, []):
            if row.recommendation_id not in seen_ids:
                seen_ids.add(row.recommendation_id)
                ordered.append(row)
    return ordered
