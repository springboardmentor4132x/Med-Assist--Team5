
from pathlib import Path

import pandas as pd


# Project-root dataset location
PROJECT_ROOT = Path(__file__).resolve().parents[2]

BRFSS_FILE = (
    PROJECT_ROOT
    / "dataset"
    / "brfss"
    / "LLCP2025XPT"
    / "LLCP2025.XPT"
)

CHUNK_SIZE = 25000

# Definitions based on the 2025 BRFSS codebook.
# Special response categories are excluded from the denominator.
INDICATORS = {
    "general_health_fair_poor": {
        "column": "GENHLTH",
        "valid": [1, 2, 3, 4, 5],
        "positive": [4, 5],
        "label": "Fair or poor general health",
    },
    "high_blood_pressure": {
        "column": "BPHIGH6",
        "valid": [1, 2, 3, 4],
        "positive": [1],
        "label": "Reported high blood pressure",
    },
    "high_cholesterol": {
        "column": "TOLDHI3",
        "valid": [1, 2],
        "positive": [1],
        "label": "Reported high cholesterol",
    },
    "heart_attack_history": {
        "column": "CVDINFR4",
        "valid": [1, 2],
        "positive": [1],
        "label": "Reported heart attack history",
    },
    "stroke_history": {
        "column": "CVDSTRK3",
        "valid": [1, 2],
        "positive": [1],
        "label": "Reported stroke history",
    },
    "diabetes": {
        "column": "DIABETE4",
        "valid": [1, 2, 3, 4],
        "positive": [1],
        "label": "Reported diabetes",
    },
    "smoking_history": {
        "column": "SMOKE100",
        "valid": [1, 2],
        "positive": [1],
        "label": "Smoked at least 100 cigarettes",
    },
    "physical_activity": {
        "column": "EXERANY2",
        "valid": [1, 2],
        "positive": [1],
        "label": "Physical activity in past 30 days",
    },
}


def get_brfss_summary():
    """
    Calculate descriptive BRFSS population indicators.

    Uses the final BRFSS survey weight (_LLCPWT).
    Reads the XPT file in chunks to limit memory usage.

    These are descriptive weighted proportions.
    This function does not calculate survey-design-adjusted
    standard errors or confidence intervals.
    """

    if not BRFSS_FILE.exists():
        raise FileNotFoundError(
            f"BRFSS dataset not found: {BRFSS_FILE}"
        )

    required_columns = {
        "_LLCPWT",
        *[item["column"] for item in INDICATORS.values()],
    }

    stats = {
        key: {
            "valid_responses": 0,
            "excluded_responses": 0,
            "positive_responses": 0,
            "valid_weight": 0.0,
            "positive_weight": 0.0,
        }
        for key in INDICATORS
    }

    total_records = 0

    reader = pd.read_sas(
        BRFSS_FILE,
        format="xport",
        encoding="utf-8",
        chunksize=CHUNK_SIZE,
    )

    for chunk in reader:
        missing_columns = required_columns - set(chunk.columns)

        if missing_columns:
            raise ValueError(
                "Missing required BRFSS columns: "
                + ", ".join(sorted(missing_columns))
            )

        total_records += len(chunk)

        weights = chunk["_LLCPWT"]

        valid_weights = (
            weights.notna()
            & (weights > 0)
        )

        for key, definition in INDICATORS.items():
            values = chunk[definition["column"]]

            valid = (
                values.isin(definition["valid"])
                & valid_weights
            )

            positive = (
                values.isin(definition["positive"])
                & valid
            )

            item = stats[key]

            item["valid_responses"] += int(valid.sum())
            item["excluded_responses"] += int(
                len(chunk) - valid.sum()
            )
            item["positive_responses"] += int(positive.sum())

            item["valid_weight"] += float(
                weights[valid].sum()
            )

            item["positive_weight"] += float(
                weights[positive].sum()
            )

    results = []

    for key, definition in INDICATORS.items():
        item = stats[key]

        valid_count = item["valid_responses"]
        positive_count = item["positive_responses"]
        valid_weight = item["valid_weight"]

        unweighted_percentage = (
            positive_count / valid_count * 100
            if valid_count else None
        )

        weighted_percentage = (
            item["positive_weight"] / valid_weight * 100
            if valid_weight > 0 else None
        )

        results.append({
            "indicator": key,
            "label": definition["label"],
            "variable": definition["column"],
            "valid_responses": valid_count,
            "excluded_responses": item["excluded_responses"],
            "positive_responses": positive_count,
            "unweighted_percentage": (
                round(unweighted_percentage, 2)
                if unweighted_percentage is not None else None
            ),
            "weighted_percentage": (
                round(weighted_percentage, 2)
                if weighted_percentage is not None else None
            ),
        })

    return {
        "dataset": "CDC Behavioral Risk Factor Surveillance System",
        "survey_year": 2025,
        "total_records": total_records,
        "weight_variable": "_LLCPWT",
        "analysis_type": "Descriptive population-level weighted estimates",
        "confidence_intervals": False,
        "clinical_prediction": False,
        "disclaimer": (
            "These are descriptive US population survey estimates, "
            "not individual patient predictions or clinical diagnoses. "
            "They do not include survey-design-adjusted confidence "
            "intervals or standard errors."
        ),
        "indicators": results,
    }
