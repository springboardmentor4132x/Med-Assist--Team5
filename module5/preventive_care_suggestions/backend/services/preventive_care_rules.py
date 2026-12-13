"""
MedAssist AI - Module 5 (Component 2): Preventive Care Suggestions Rules & Knowledge Base Seed.

Strictly scoped to Component 2 (Preventive Care Suggestions).
Does NOT include Healthcare Recommendations, Lifestyle Advice, or Follow-up Guidance.

Medical Safety & Verification:
- Educational preventive guidance only; never prescribes medicines or dosages.
- Every rule includes an explicit official public-health reference (WHO, CDC, AHA, NIDDK, GINA, NINDS/NIH).
- Never invents unverified disease mappings or clinical probabilities.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Set, Tuple

PREVENTIVE_CARE_TYPE = "preventive_care"

MEDICAL_DISCLAIMER = (
    "These preventive care suggestions provide general educational health information "
    "based on public-health guidelines. They are not a medical diagnosis, do not prescribe "
    "medications, and do not guarantee prevention or treatment of any condition. Always "
    "consult a qualified healthcare professional for personalized medical advice."
)

EMERGENCY_PRIORITY_WARNING = (
    "Potential emergency warning symptoms were identified. Seek immediate medical attention "
    "or contact local emergency services right away. Preventive care suggestions must not "
    "delay or replace urgent emergency evaluation."
)

INSUFFICIENT_DATA_MESSAGE = (
    "Insufficient health assessment information is available to generate personalized "
    "preventive care suggestions reliably. Please complete a symptom assessment or provide "
    "valid clinical context."
)


@dataclass(frozen=True)
class PreventiveRuleSeed:
    """Verified preventive care rule record stored in RecommendationKnowledgeBase."""

    condition_name: str
    recommendation_text: str
    relevance_reason: str
    source: str
    recommendation_type: str = PREVENTIVE_CARE_TYPE
    is_active: bool = True


# Curated, source-referenced preventive care knowledge base entries.
PREVENTIVE_CARE_SEED_DATA: Tuple[PreventiveRuleSeed, ...] = (
    # --- Hypertension / High Blood Pressure ---
    PreventiveRuleSeed(
        condition_name="Hypertension",
        recommendation_text=(
            "Monitor blood pressure periodically using a validated cuff and attend "
            "scheduled preventive check-ups with a qualified healthcare professional."
        ),
        relevance_reason=(
            "Regular blood pressure monitoring helps track cardiovascular trends when "
            "elevated blood pressure or hypertension is identified."
        ),
        source="WHO - Hypertension Fact Sheet; CDC - High Blood Pressure",
    ),
    PreventiveRuleSeed(
        condition_name="Hypertension",
        recommendation_text=(
            "Limit excess dietary sodium and favor meals rich in vegetables, fruits, "
            "and whole grains as part of balanced preventive nutrition."
        ),
        relevance_reason=(
            "Reducing dietary sodium intake is an established population-level measure "
            "to help prevent complications associated with elevated blood pressure."
        ),
        source="WHO - Sodium Reduction Guidelines; American Heart Association (AHA)",
    ),
    # --- High Cholesterol ---
    PreventiveRuleSeed(
        condition_name="High Cholesterol",
        recommendation_text=(
            "Reduce intake of saturated and trans fats, choose high-fiber whole foods, "
            "and discuss periodic cholesterol screening with your clinician."
        ),
        relevance_reason=(
            "Lowering saturated/trans fat intake and tracking lipid levels support "
            "preventive cardiovascular care when elevated cholesterol is reported."
        ),
        source="CDC - Preventing High Cholesterol; American Heart Association (AHA)",
    ),
    PreventiveRuleSeed(
        condition_name="High Cholesterol",
        recommendation_text=(
            "Maintain regular moderate aerobic activity as medically appropriate and "
            "avoid tobacco smoke exposure."
        ),
        relevance_reason=(
            "Routine physical activity and tobacco avoidance help protect blood vessel "
            "health alongside cholesterol management."
        ),
        source="CDC - Heart Disease Prevention; WHO - Cardiovascular Diseases",
    ),
    # --- Coronary Artery Disease ---
    PreventiveRuleSeed(
        condition_name="Coronary Artery Disease",
        recommendation_text=(
            "Attend routine preventive evaluations to monitor blood pressure, lipid "
            "levels, and blood sugar with a qualified clinician."
        ),
        relevance_reason=(
            "Controlling major vascular factors helps reduce ongoing strain when "
            "coronary artery risk concerns are flagged."
        ),
        source="CDC - Coronary Artery Disease Prevention; WHO",
    ),
    PreventiveRuleSeed(
        condition_name="Coronary Artery Disease",
        recommendation_text=(
            "Avoid smoking and secondhand tobacco smoke exposure to reduce preventable "
            "cardiovascular irritation."
        ),
        relevance_reason=(
            "Tobacco smoke accelerates arterial injury and increases preventable cardiac events."
        ),
        source="WHO - Tobacco & Cardiovascular Health; CDC",
    ),
    # --- Diabetes Mellitus ---
    PreventiveRuleSeed(
        condition_name="Diabetes Mellitus",
        recommendation_text=(
            "Keep regular preventive medical check-ups for blood glucose monitoring, "
            "eye exams, foot checks, and kidney health screening."
        ),
        relevance_reason=(
            "Routine preventive screenings detect early microvascular changes associated "
            "with diabetes-related concerns."
        ),
        source="CDC - Prevent Diabetes Complications; NIDDK",
    ),
    PreventiveRuleSeed(
        condition_name="Diabetes Mellitus",
        recommendation_text=(
            "Choose balanced meals with limited added sugars and refined carbohydrates, "
            "and engage in regular physical activity as cleared by a clinician."
        ),
        relevance_reason=(
            "Consistent meal planning and clinician-cleared physical activity support "
            "steady blood glucose control."
        ),
        source="WHO - Diabetes Fact Sheet; CDC - Diabetes Prevention",
    ),
    # --- Asthma ---
    PreventiveRuleSeed(
        condition_name="Asthma",
        recommendation_text=(
            "Identify and minimize exposure to airborne triggers such as tobacco smoke, "
            "indoor dust, mold, and strong chemical fumes."
        ),
        relevance_reason=(
            "Reducing environmental airway irritants helps prevent symptom flare-ups in "
            "individuals with asthma concerns."
        ),
        source="CDC - Asthma Prevention; Global Initiative for Asthma (GINA)",
    ),
    PreventiveRuleSeed(
        condition_name="Asthma",
        recommendation_text=(
            "Consult a healthcare provider about staying current with recommended "
            "seasonal respiratory vaccinations."
        ),
        relevance_reason=(
            "Preventing viral respiratory infections lowers the risk of asthma exacerbations."
        ),
        source="CDC - Asthma & Respiratory Vaccines",
    ),
    # --- COPD ---
    PreventiveRuleSeed(
        condition_name="Chronic Obstructive Pulmonary Disease (COPD)",
        recommendation_text=(
            "Avoid tobacco smoke and indoor or occupational dust and fumes to protect "
            "lung function from further irritation."
        ),
        relevance_reason=(
            "Smoke and pollutant avoidance is the primary preventive measure against COPD progression."
        ),
        source="WHO - COPD Fact Sheet; CDC - COPD Basics",
    ),
    PreventiveRuleSeed(
        condition_name="Chronic Obstructive Pulmonary Disease (COPD)",
        recommendation_text=(
            "Discuss recommended seasonal influenza, COVID-19, and pneumococcal "
            "vaccinations with a qualified clinician."
        ),
        relevance_reason=(
            "Immunizations help prevent severe lower-respiratory infections in vulnerable lungs."
        ),
        source="CDC - Lung Health & Vaccination; WHO",
    ),
    # --- Respiratory Viral Infections (Influenza, Common Cold, COVID-19, Bronchitis, Pneumonia, Sinusitis) ---
    PreventiveRuleSeed(
        condition_name="Respiratory Infection Prevention",
        recommendation_text=(
            "Wash hands frequently with soap and water for at least 20 seconds (or use "
            "alcohol-based hand sanitizer) and cover coughs or sneezes."
        ),
        relevance_reason=(
            "Hand hygiene and respiratory etiquette reduce transmission and re-exposure "
            "for respiratory symptoms or viral respiratory concerns."
        ),
        source="CDC - Respiratory Hygiene & Handwashing; WHO",
    ),
    PreventiveRuleSeed(
        condition_name="Respiratory Infection Prevention",
        recommendation_text=(
            "Ensure indoor spaces are well ventilated and discuss recommended seasonal "
            "respiratory vaccines with a healthcare professional."
        ),
        relevance_reason=(
            "Ventilation and immunization help prevent acquisition and spread of respiratory infections."
        ),
        source="WHO - Infection Prevention & Control; CDC",
    ),
    # --- Allergic Rhinitis ---
    PreventiveRuleSeed(
        condition_name="Allergic Rhinitis",
        recommendation_text=(
            "Reduce indoor allergen buildup by keeping living areas well ventilated, "
            "washing bedding regularly, and limiting dust or pet dander exposure."
        ),
        relevance_reason=(
            "Environmental allergen control helps prevent recurrent nasal and sinus irritation."
        ),
        source="CDC - Indoor Environmental Quality & Allergens",
    ),
    # --- Vector-Borne Fevers (Dengue Fever, Malaria) ---
    PreventiveRuleSeed(
        condition_name="Vector-Borne Disease Prevention",
        recommendation_text=(
            "Use approved insect repellents, wear long-sleeved protective clothing, and "
            "eliminate standing water or use window screens and bed nets in mosquito-prone areas."
        ),
        relevance_reason=(
            "Mosquito bite prevention is the primary public-health barrier against dengue "
            "and malaria transmission."
        ),
        source="WHO - Vector-Borne Diseases; CDC - Mosquito Bite Prevention",
    ),
    # --- Gastroenteritis / Typhoid Fever / GI Hygiene ---
    PreventiveRuleSeed(
        condition_name="Gastrointestinal & Food Hygiene",
        recommendation_text=(
            "Wash hands thoroughly with soap and clean water before preparing or eating "
            "food and after using the restroom."
        ),
        relevance_reason=(
            "Strict hand hygiene helps prevent spread and recurrence of gastrointestinal infections."
        ),
        source="WHO - Food Safety & Hand Hygiene; CDC",
    ),
    PreventiveRuleSeed(
        condition_name="Gastrointestinal & Food Hygiene",
        recommendation_text=(
            "Consume safe, clean drinking water and thoroughly cooked, properly stored foods."
        ),
        relevance_reason=(
            "Safe food and water handling prevents waterborne and foodborne gastrointestinal illness."
        ),
        source="WHO - Five Keys to Safer Food; CDC",
    ),
    # --- Urinary Tract Infection (UTI) ---
    PreventiveRuleSeed(
        condition_name="Urinary Tract Infection (UTI)",
        recommendation_text=(
            "Maintain adequate daily hydration with clean water (unless restricted by a "
            "clinician) and practice gentle routine personal hygiene."
        ),
        relevance_reason=(
            "Regular hydration supports urinary tract flushing and helps reduce recurrent UTI risk."
        ),
        source="NIDDK (NIH) - Bladder Infection Prevention",
    ),
    # --- Osteoporosis ---
    PreventiveRuleSeed(
        condition_name="Osteoporosis",
        recommendation_text=(
            "Include dietary sources of calcium and vitamin D as part of a balanced diet "
            "and discuss bone density screening with a healthcare provider."
        ),
        relevance_reason=(
            "Adequate nutrition and preventive screening help detect and slow bone loss."
        ),
        source="WHO - Bone Health; CDC - Bone & Fall Prevention",
    ),
    PreventiveRuleSeed(
        condition_name="Osteoporosis",
        recommendation_text=(
            "Keep walkways clutter-free with good lighting to help prevent falls, and "
            "engage in safe weight-bearing movement as advised by a clinician."
        ),
        relevance_reason=(
            "Fall prevention reduces fracture risk when bone fragility concerns are present."
        ),
        source="CDC - STEADI Older Adult Fall Prevention",
    ),
    # --- Migraine ---
    PreventiveRuleSeed(
        condition_name="Migraine",
        recommendation_text=(
            "Maintain regular sleep habits, steady hydration, and keep a simple symptom "
            "trigger log to review with a healthcare professional."
        ),
        relevance_reason=(
            "Consistent sleep and trigger awareness help reduce avoidable migraine episodes."
        ),
        source="NINDS (NIH) - Migraine Information",
    ),
    # --- General Preventive Care (Used only when no specific condition matches, with context) ---
    PreventiveRuleSeed(
        condition_name="General Preventive Care",
        recommendation_text=(
            "Maintain a balanced diet, regular sleep habits, clinician-appropriate physical "
            "activity, and avoid smoking."
        ),
        relevance_reason=(
            "Foundational preventive habits support overall health when no specific mapped "
            "chronic condition is identified."
        ),
        source="WHO - Healthy Living Recommendations",
    ),
    PreventiveRuleSeed(
        condition_name="General Preventive Care",
        recommendation_text=(
            "Attend periodic preventive health check-ups and follow guidance from qualified "
            "healthcare professionals for age-appropriate screenings."
        ),
        relevance_reason=(
            "Routine primary care visits help identify emerging health concerns early."
        ),
        source="CDC - Preventive Health Care",
    ),
)

# Explicit mapping from Module 3 disease names (lowercase) to verified KB condition_name.
DISEASE_TO_KB_CONDITION: Dict[str, str] = {
    "hypertension": "Hypertension",
    "coronary artery disease": "Coronary Artery Disease",
    "diabetes mellitus": "Diabetes Mellitus",
    "asthma": "Asthma",
    "chronic obstructive pulmonary disease (copd)": "Chronic Obstructive Pulmonary Disease (COPD)",
    "influenza": "Respiratory Infection Prevention",
    "common cold": "Respiratory Infection Prevention",
    "covid-19 / acute respiratory syndrome": "Respiratory Infection Prevention",
    "pneumonia": "Respiratory Infection Prevention",
    "bronchitis": "Respiratory Infection Prevention",
    "sinusitis": "Respiratory Infection Prevention",
    "allergic rhinitis": "Allergic Rhinitis",
    "dengue fever": "Vector-Borne Disease Prevention",
    "malaria": "Vector-Borne Disease Prevention",
    "gastroenteritis": "Gastrointestinal & Food Hygiene",
    "typhoid fever": "Gastrointestinal & Food Hygiene",
    "urinary tract infection (uti)": "Urinary Tract Infection (UTI)",
    "osteoporosis": "Osteoporosis",
    "migraine": "Migraine",
}

UNCERTAIN_PREDICTION_MARKERS = {
    "",
    "negative",
    "positive",
    "other viral or bacterial infections",
    "unknown",
}

_RESPIRATORY_SYMPTOMS = {
    "cough",
    "sore throat",
    "runny nose",
    "fever",
    "chills",
}
_GI_SYMPTOMS = {
    "nausea",
    "vomiting",
    "diarrhea",
    "stomach pain",
    "abdominal pain",
}


def resolve_preventive_context(
    *,
    predicted_disease: Optional[str],
    prediction_outcome: Optional[str],
    confidence_tier: Optional[str],
    top_predictions: Optional[List[dict]],
    symptoms: List[str],
    blood_pressure: Optional[str],
    cholesterol_level: Optional[str],
    age: Optional[int],
) -> Tuple[List[str], List[str], bool, Optional[str]]:
    """
    Determines mapped KB condition names, unmapped diseases, and uncertainty state
    from verified Module 3 / PatientSymptom fields without inventing risk categories.
    """
    concerns: List[str] = []
    unmapped_conditions: List[str] = []

    def add_concern(name: str) -> None:
        if name not in concerns:
            concerns.append(name)

    # 1. Inspect Module 3 prediction & uncertainty signals
    raw_disease = (predicted_disease or "").strip()
    disease_key = raw_disease.lower()
    outcome_key = (prediction_outcome or "").strip().lower()
    conf_key = (confidence_tier or "").strip().lower()

    has_multiple_competing = bool(top_predictions and len(top_predictions) > 1)
    is_experimental_tier = any(
        token in conf_key
        for token in ("experimental", "unvalidated", "low", "uncertain")
    )
    is_generic_or_binary = (
        disease_key in UNCERTAIN_PREDICTION_MARKERS
        or outcome_key in {"negative", "positive"}
    )

    prediction_uncertain = False
    uncertainty_notice: Optional[str] = None

    if raw_disease:
        if disease_key in DISEASE_TO_KB_CONDITION:
            add_concern(DISEASE_TO_KB_CONDITION[disease_key])
        elif disease_key not in UNCERTAIN_PREDICTION_MARKERS:
            unmapped_conditions.append(raw_disease)

    if raw_disease or outcome_key or top_predictions:
        if is_experimental_tier or is_generic_or_binary or has_multiple_competing:
            prediction_uncertain = True
            uncertainty_notice = (
                "Module 3 prediction output is an experimental, unvalidated screening "
                "signal rather than a confirmed diagnosis. Discuss these results with "
                "a qualified healthcare professional."
            )

    # 2. Inspect verified PatientSymptom vitals (High BP / High Cholesterol)
    bp_clean = (blood_pressure or "").strip().capitalize()
    if bp_clean == "High":
        add_concern("Hypertension")

    chol_clean = (cholesterol_level or "").strip().capitalize()
    if chol_clean == "High":
        add_concern("High Cholesterol")

    # 3. Inspect verified reported symptoms for non-emergency hygiene/preventive context
    norm_symptoms: Set[str] = {s.strip().lower() for s in symptoms if s and s.strip()}
    if norm_symptoms & _RESPIRATORY_SYMPTOMS:
        add_concern("Respiratory Infection Prevention")

    if norm_symptoms & _GI_SYMPTOMS:
        add_concern("Gastrointestinal & Food Hygiene")

    # 4. General Preventive Care ONLY when user provided valid symptom/vital context
    #    without any specific mapped condition and without an unmapped-only disease.
    if not concerns and not unmapped_conditions and (
        norm_symptoms or bp_clean in {"Normal", "Low"} or chol_clean in {"Normal", "Low"} or age is not None
    ):
        add_concern("General Preventive Care")

    return concerns, unmapped_conditions, prediction_uncertain, uncertainty_notice
