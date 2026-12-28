
"""
MedAssist AI - Module 2 Symptom Correlation Service

Uses all 24 symptom features from the reference dataset.
Disease labels and patient demographic columns are excluded.

This service calculates dataset-level symptom frequencies and
co-occurrence statistics. It does not predict diseases.
"""

from itertools import combinations
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATASET_PATH = (
    PROJECT_ROOT
    / "dataset"
    / "expanded_symptom_disease_dataset.csv"
)

# All 24 binary symptom features in the reference dataset.
DATASET_SYMPTOM_FEATURES = [
    "fever_chills",
    "fatigue_weakness",
    "sore_throat",
    "headache",
    "muscle_joint_aches",
    "skin_rash",
    "mouth_ulcers",
    "swollen_lymph_nodes",
    "night_sweats",
    "cough",
    "difficulty_breathing",
    "chest_pain",
    "wheezing",
    "nausea_vomiting",
    "diarrhea",
    "abdominal_pain",
    "loss_of_appetite",
    "unexplained_weight_loss",
    "dizziness",
    "stiff_neck",
    "joint_swelling",
    "painful_urination",
    "urinary_urgency",
    "itching",
]

# Only direct symptom-feature matches are used for calculations.
DIRECT_SYMPTOM_MAP = {
    "headache": "headache",
    "cough": "cough",
    "sore throat": "sore_throat",
    "skin rash": "skin_rash",
    "chest pain": "chest_pain",
    "loss of appetite": "loss_of_appetite",
    "dizziness": "dizziness",
    "difficulty breathing": "difficulty_breathing",
}

# Candidate mappings are disclosed but excluded until manually reviewed.
REVIEW_REQUIRED_MAP = {
    "fever": "fever_chills",
    "chills": "fever_chills",
    "fatigue": "fatigue_weakness",
    "weakness": "fatigue_weakness",
    "nausea": "nausea_vomiting",
    "vomiting": "nausea_vomiting",
    "joint pain": "muscle_joint_aches",
    "muscle pain": "muscle_joint_aches",
    "shortness of breath": "difficulty_breathing",
    "stomach pain": "abdominal_pain",
}


def load_symptom_dataset():
    """Load and validate all 24 symptom features."""

    if not DATASET_PATH.exists():
        raise FileNotFoundError(
            f"Symptom correlation dataset not found: {DATASET_PATH}"
        )

    dataframe = pd.read_csv(DATASET_PATH)

    missing_features = [
        feature
        for feature in DATASET_SYMPTOM_FEATURES
        if feature not in dataframe.columns
    ]

    if missing_features:
        raise ValueError(
            f"Dataset is missing symptom features: {missing_features}"
        )

    # Deliberately exclude disease labels, age, gender and other fields.
    features = dataframe[DATASET_SYMPTOM_FEATURES].copy()

    for column in DATASET_SYMPTOM_FEATURES:
        features[column] = pd.to_numeric(
            features[column],
            errors="coerce"
        )

    if features.isnull().any().any():
        raise ValueError(
            "Dataset contains missing or invalid symptom feature values."
        )

    if not features.isin([0, 1]).all().all():
        raise ValueError(
            "Symptom correlation features must contain only 0 or 1."
        )

    if features.empty:
        raise ValueError(
            "Symptom correlation dataset contains no records."
        )

    return features


def analyze_symptom_correlations(selected_symptoms):
    """
    Calculate frequencies and co-occurrence for directly
    mapped symptoms selected by the authenticated patient.
    """

    if not isinstance(selected_symptoms, list):
        raise ValueError("Selected symptoms must be provided as a list.")

    normalized = []

    for symptom in selected_symptoms:
        if not isinstance(symptom, str) or not symptom.strip():
            raise ValueError("Each selected symptom must be a non-empty string.")

        normalized.append(symptom.strip().lower())

    if not normalized:
        raise ValueError("At least one symptom is required.")

    if len(normalized) != len(set(normalized)):
        raise ValueError("Duplicate symptoms are not allowed.")

    matched = []
    review_required = []
    unsupported = []

    for symptom in normalized:
        if symptom in DIRECT_SYMPTOM_MAP:
            matched.append({
                "symptom": symptom,
                "dataset_feature": DIRECT_SYMPTOM_MAP[symptom],
            })

        elif symptom in REVIEW_REQUIRED_MAP:
            review_required.append({
                "symptom": symptom,
                "candidate_feature": REVIEW_REQUIRED_MAP[symptom],
                "status": "manual_mapping_review_required",
            })

        else:
            unsupported.append(symptom)

    dataset = load_symptom_dataset()
    total_records = len(dataset)

    selected_features = list(dict.fromkeys(
        item["dataset_feature"] for item in matched
    ))

    feature_frequencies = []

    for feature in selected_features:
        positive_count = int(dataset[feature].sum())

        feature_frequencies.append({
            "feature": feature,
            "positive_records": positive_count,
            "total_records": total_records,
            "prevalence_percent": round(
                positive_count / total_records * 100, 2
            ),
        })

    co_occurrences = []

    for first, second in combinations(selected_features, 2):
        both_present = (
            (dataset[first] == 1)
            & (dataset[second] == 1)
        )

        count = int(both_present.sum())

        union_count = int(
            (
                (dataset[first] == 1)
                | (dataset[second] == 1)
            ).sum()
        )

        co_occurrences.append({
            "feature_a": first,
            "feature_b": second,
            "co_occurrence_records": count,
            "dataset_prevalence_percent": round(
                count / total_records * 100, 2
            ),
            "jaccard_percent": round(
                count / union_count * 100, 2
            ) if union_count else 0,
        })

    return {
        "dataset": {
            "name": DATASET_PATH.name,
            "total_records": total_records,
            "correlation_feature_count": len(dataset.columns),
        },
        "mapping": {
            "matched": matched,
            "review_required": review_required,
            "unsupported": unsupported,
        },
        "feature_frequencies": feature_frequencies,
        "co_occurrences": co_occurrences,
        "analysis_notice": (
            "These are statistical associations in the reference "
            "dataset, not disease predictions, diagnoses, or proof "
            "of causation. Only directly mapped symptoms are included "
            "in calculations. Review-required and unsupported symptoms "
            "are excluded from correlation calculations."
        ),
    }
