
"""
MedAssist AI - Expanded Disease Prediction Service

Educational multi-symptom prediction using the 33-class model.

Features:
- 24 binary symptom features.
- Patient demographic and health information.
- Top-three disease predictions.
- Transparent symptom matching.
- Educational clinical explanations.

IMPORTANT:
This system is an educational decision-support prototype.
It is not a diagnostic or clinically validated medical system.
"""

import json
import re
from pathlib import Path

import joblib
import pandas as pd

from backend.services.expanded_disease_knowledge import (
    generate_clinical_explanation,
)


# ---------------------------------------------------------
# 1. MODEL AND METADATA PATHS
# ---------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

MODEL_PATH = (
    PROJECT_ROOT
    / "ml_models"
    / "expanded_disease_model.pkl"
)

METADATA_PATH = (
    PROJECT_ROOT
    / "ml_models"
    / "expanded_disease_model_metadata.json"
)

if not MODEL_PATH.exists():
    raise FileNotFoundError(
        f"Expanded model not found: {MODEL_PATH}"
    )

if not METADATA_PATH.exists():
    raise FileNotFoundError(
        f"Model metadata not found: {METADATA_PATH}"
    )


# ---------------------------------------------------------
# 2. LOAD TRAINED MODEL
# ---------------------------------------------------------

model = joblib.load(MODEL_PATH)

with open(
    METADATA_PATH,
    "r",
    encoding="utf-8"
) as file:
    metadata = json.load(file)

MODEL_FEATURES = list(model.feature_names_in_)

if MODEL_FEATURES != metadata.get("features"):
    raise ValueError(
        "Expanded model features do not match metadata."
    )


# ---------------------------------------------------------
# 3. SYMPTOM MAPPING
# ---------------------------------------------------------

SYMPTOM_MAP = {
    "fever_chills": [
        "fever",
        "chill",
        "chills",
        "high temperature",
        "pyrexia",
    ],

    "fatigue_weakness": [
        "fatigue",
        "weakness",
        "exhaustion",
        "lethargy",
        "tiredness",
    ],

    "sore_throat": [
        "sore throat",
        "throat pain",
        "pharyngitis",
        "pain swallowing",
    ],

    "headache": [
        "headache",
        "migraine",
        "head pain",
    ],

    "muscle_joint_aches": [
        "muscle pain",
        "joint pain",
        "muscle ache",
        "joint ache",
        "body aches",
        "myalgia",
        "arthralgia",
        "body pain",
    ],

    "skin_rash": [
        "rash",
        "skin rash",
        "skin lesion",
        "lesion",
        "spots",
        "hives",
        "erythema",
    ],

    "mouth_ulcers": [
        "mouth ulcer",
        "mouth ulcers",
        "oral sores",
        "canker sores",
    ],

    "swollen_lymph_nodes": [
        "swollen lymph nodes",
        "swollen glands",
        "lymphadenopathy",
    ],

    "night_sweats": [
        "night sweat",
        "night sweats",
        "nocturnal sweating",
    ],

    "cough": [
        "cough",
        "coughing",
        "dry cough",
        "productive cough",
    ],

    "difficulty_breathing": [
        "difficulty breathing",
        "breathless",
        "shortness of breath",
        "dyspnea",
    ],

    "chest_pain": [
        "chest pain",
        "angina",
        "chest tightness",
        "chest pressure",
    ],

    "wheezing": [
        "wheezing",
        "wheeze",
        "stridor",
    ],

    "nausea_vomiting": [
        "nausea",
        "vomit",
        "vomiting",
        "emesis",
    ],

    "diarrhea": [
        "diarrhea",
        "loose stool",
        "watery stool",
    ],

    "abdominal_pain": [
        "abdominal pain",
        "stomach pain",
        "stomach ache",
        "belly pain",
        "cramps",
    ],

    "loss_of_appetite": [
        "loss of appetite",
        "poor appetite",
        "lack of appetite",
        "no appetite",
    ],

    "unexplained_weight_loss": [
        "weight loss",
        "losing weight",
        "unintentional weight loss",
    ],

    "dizziness": [
        "dizziness",
        "lightheaded",
        "vertigo",
        "faint",
    ],

    "stiff_neck": [
        "stiff neck",
        "neck stiffness",
        "nuchal rigidity",
    ],

    "joint_swelling": [
        "joint swelling",
        "swollen joints",
    ],

    "painful_urination": [
        "painful urination",
        "dysuria",
        "burning urination",
    ],

    "urinary_urgency": [
        "urinary frequency",
        "urinary urgency",
        "frequent urination",
    ],

    "itching": [
        "itching",
        "pruritus",
        "itchy",
    ],
}


# ---------------------------------------------------------
# 4. SYMPTOM NORMALIZATION
# ---------------------------------------------------------

def normalize_user_symptoms(symptoms_list):
    """
    Convert symptom phrases into the model's 24 binary features.

    Uses whole-word phrase matching and basic negation handling.

    Returns:
        dict: Binary symptom feature dictionary.
    """

    # Support JSON strings and individual symptom strings.
    if isinstance(symptoms_list, str):

        try:
            symptoms_list = json.loads(symptoms_list)

        except json.JSONDecodeError:
            symptoms_list = [symptoms_list]

    # Validate input.
    if not isinstance(symptoms_list, list):
        raise ValueError(
            "Symptoms must be supplied as a list of strings."
        )

    if not all(
        isinstance(item, str)
        for item in symptoms_list
    ):
        raise ValueError(
            "Every symptom must be a string."
        )

    # Initialize all 24 symptom features to zero.
    detected = {
        key: 0
        for key in SYMPTOM_MAP
    }

    # Basic negative expressions.
    negation_pattern = re.compile(
        r"\b(?:no|not|without|denies|denied|never)\b"
    )

    # Process every symptom separately.
    for symptom in symptoms_list:

        text = re.sub(
            r"\s+",
            " ",
            symptom.lower().strip()
        )

        if not text:
            continue

        # Check each model symptom feature.
        for key, synonyms in SYMPTOM_MAP.items():

            for term in synonyms:

                # Match complete words and phrases only.
                pattern = (
                    r"(?<!\w)"
                    + re.escape(term)
                    + r"(?!\w)"
                )

                match = re.search(
                    pattern,
                    text
                )

                if not match:
                    continue

                # Check whether the matched symptom is negated.
                preceding_text = text[:match.start()]

                recent_words = preceding_text.split()[-3:]

                preceding_phrase = " ".join(recent_words)

                is_negated = bool(
                    negation_pattern.search(preceding_phrase)
                )

                # "No appetite" is itself a positive
                # description of loss of appetite.
                is_no_appetite = (
                    term == "no appetite"
                    and match.group() == "no appetite"
                )

                if is_negated and not is_no_appetite:
                    continue

                detected[key] = 1

                break

    return detected


# ---------------------------------------------------------
# 5. PREPARE INDIVIDUAL SYMPTOM MATCHING
# ---------------------------------------------------------

def identify_symptom_matches(raw_symptoms):
    """
    Separate reported symptoms into:

    1. Symptoms activating at least one supported model feature.
    2. Symptoms not represented by supported model features.

    Returns:
        tuple: (model_matched_symptoms, unrecognized_symptoms)
    """

    # Support a JSON-encoded symptom list.
    if isinstance(raw_symptoms, str):

        try:
            parsed_symptoms = json.loads(raw_symptoms)

            if isinstance(parsed_symptoms, list):
                raw_symptoms = parsed_symptoms
            else:
                raw_symptoms = [raw_symptoms]

        except json.JSONDecodeError:
            raw_symptoms = [raw_symptoms]

    if not isinstance(raw_symptoms, list):
        raise ValueError(
            "Symptoms must be supplied as a list of strings."
        )

    if not all(
        isinstance(symptom, str)
        for symptom in raw_symptoms
    ):
        raise ValueError(
            "Every symptom must be a string."
        )

    model_matched_symptoms = []
    unrecognized_symptoms = []

    for symptom in raw_symptoms:

        cleaned_symptom = symptom.strip()

        if not cleaned_symptom:
            continue

        # Normalize each symptom independently.
        individual_features = normalize_user_symptoms(
            [cleaned_symptom]
        )

        if any(individual_features.values()):

            model_matched_symptoms.append(
                cleaned_symptom
            )

        else:

            unrecognized_symptoms.append(
                cleaned_symptom
            )

    return (
        model_matched_symptoms,
        unrecognized_symptoms,
    )


# ---------------------------------------------------------
# 6. DISEASE PREDICTION
# ---------------------------------------------------------

def predict_outcome(patient_data: dict) -> dict:
    """
    Return the top three model predictions and
    educational clinical explanations.
    """

    if not isinstance(patient_data, dict):
        raise ValueError(
            "Patient data must be an object."
        )

    # -----------------------------------------------------
    # PATIENT SYMPTOMS
    # -----------------------------------------------------

    raw_symptoms = patient_data.get(
        "symptoms",
        []
    )

    # Convert symptoms into the model's binary features.
    symptom_features = normalize_user_symptoms(
        raw_symptoms
    )

    # Identify individually recognized and unrecognized symptoms.
    (
        model_matched_symptoms,
        unrecognized_symptoms,
    ) = identify_symptom_matches(raw_symptoms)

    # -----------------------------------------------------
    # PATIENT AGE
    # -----------------------------------------------------

    age = int(
        patient_data.get("Age")
        or patient_data.get("age")
        or 30
    )

    if not 0 <= age <= 120:
        raise ValueError(
            "Age must be between 0 and 120."
        )

    # -----------------------------------------------------
    # PATIENT GENDER
    # -----------------------------------------------------

    gender = (
        patient_data.get("Gender")
        or patient_data.get("gender")
        or "Female"
    ).capitalize()

    if gender not in ("Male", "Female"):
        raise ValueError(
            "Gender must be Male or Female."
        )

    # -----------------------------------------------------
    # BLOOD PRESSURE
    # -----------------------------------------------------

    bp = (
        patient_data.get("Blood Pressure")
        or patient_data.get("blood_pressure")
        or "Normal"
    ).capitalize()

    if bp not in ("Low", "Normal", "High"):
        raise ValueError(
            "Blood pressure must be Low, Normal or High."
        )

    # -----------------------------------------------------
    # CHOLESTEROL
    # -----------------------------------------------------

    cholesterol = (
        patient_data.get("Cholesterol Level")
        or patient_data.get("cholesterol_level")
        or "Normal"
    ).capitalize()

    if cholesterol not in ("Low", "Normal", "High"):
        raise ValueError(
            "Cholesterol must be Low, Normal or High."
        )

    # -----------------------------------------------------
    # 7. CREATE MODEL INPUT
    # -----------------------------------------------------

    input_record = {
        **symptom_features,
        "Age": age,
        "Gender": gender,
        "Blood Pressure": bp,
        "Cholesterol Level": cholesterol,
    }

    input_df = pd.DataFrame(
        [input_record]
    )

    # Encode categorical variables.
    input_encoded = pd.get_dummies(
        input_df,
        columns=[
            "Gender",
            "Blood Pressure",
            "Cholesterol Level",
        ],
        dtype=int,
    )

    # Preserve the exact trained model feature order.
    input_encoded = input_encoded.reindex(
        columns=MODEL_FEATURES,
        fill_value=0,
    )

    # -----------------------------------------------------
    # 8. MODEL PREDICTION
    # -----------------------------------------------------

    probabilities = model.predict_proba(
        input_encoded
    )[0]

    classes = list(model.classes_)

    # Select the three highest model scores.
    top_indices = probabilities.argsort()[-3:][::-1]

    top_predictions = []

    # -----------------------------------------------------
    # 9. GENERATE CLINICAL EXPLANATIONS
    # -----------------------------------------------------

    # Prepare explanation data once for all predictions.
    explanation_patient_data = dict(patient_data)

    explanation_patient_data["model_matched_symptoms"] = (
        model_matched_symptoms
    )

    explanation_patient_data["unrecognized_symptoms"] = (
        unrecognized_symptoms
    )

    for rank, index in enumerate(
        top_indices,
        start=1
    ):

        disease = str(classes[index])

        raw_score = float(
            probabilities[index]
        )

        # Generate the clinical explanation.
        explanation = generate_clinical_explanation(
            disease=disease,
            patient_data=explanation_patient_data,
            model_score=raw_score,
            rank=rank,
        )

        explanation["raw_model_probability"] = round(
            raw_score,
            4
        )

        top_predictions.append(
            explanation
        )

    # -----------------------------------------------------
    # 10. PRIMARY PREDICTION
    # -----------------------------------------------------

    primary = top_predictions[0]

    # -----------------------------------------------------
    # 11. FINAL PREDICTION RESPONSE
    # -----------------------------------------------------

    return {
        "prediction": primary["disease"],

        "primary_prediction": primary,

        "top_predictions": top_predictions,

        "predicted_disease": primary["disease"],

        "confidence": primary["confidence_tier"],

        "clinical_reason": primary["clinical_reason"],

        "cause_of_disease": primary["cause"],

        "pathophysiology": primary["pathophysiology"],

        "category": primary["category"],

        "recommended_action": primary["recommended_action"],

        "urgency": primary["urgency"],

        "patient_name": (
            patient_data.get("patient_name")
            or "Anonymous Patient"
        ),

        "notice": (
            "Educational decision-support demonstration only. "
            "Model predictions are not diagnoses or clinically "
            "validated probabilities. Consult a qualified "
            "healthcare professional."
        ),
    }


# ---------------------------------------------------------
# 12. MODULE LOAD MESSAGE
# ---------------------------------------------------------

print(
    "MedAssist AI expanded disease prediction service "
    "loaded successfully!"
)
