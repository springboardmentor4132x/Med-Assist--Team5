
"""
MedAssist AI - Module 3
Independent evaluation of the expanded 33-disease model.

IMPORTANT:
- Uses a stratified train/test split.
- Evaluates only on held-out test records.
- Does NOT overwrite the active prediction model.
- Results measure performance on the supplied dataset,
  not real-world clinical accuracy.
"""

import hashlib
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    precision_recall_fscore_support,
)
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import OneHotEncoder
from sklearn.pipeline import Pipeline


# --------------------------------------------------
# 1. Paths and configuration
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATASET_PATH = (
    PROJECT_ROOT
    / "dataset"
    / "expanded_symptom_disease_dataset.csv"
)

OUTPUT_DIR = PROJECT_ROOT / "ml_models"

MODEL_OUTPUT = (
    OUTPUT_DIR / "expanded_disease_evaluation_model.pkl"
)

REPORT_OUTPUT = (
    OUTPUT_DIR / "expanded_disease_evaluation_report.json"
)

CONFUSION_OUTPUT = (
    OUTPUT_DIR / "expanded_disease_confusion_matrix.csv"
)

RANDOM_STATE = 42
TEST_SIZE = 0.20


# --------------------------------------------------
# 2. Load and validate dataset
# --------------------------------------------------

print("\n===== MEDASSIST MODULE 3 EVALUATION =====")

if not DATASET_PATH.exists():
    raise FileNotFoundError(
        f"Dataset not found: {DATASET_PATH}"
    )

df = pd.read_csv(DATASET_PATH)

if "Disease" not in df.columns:
    raise ValueError("Target column 'Disease' is missing.")

if df.isnull().any().any():
    raise ValueError(
        "Dataset contains missing values. "
        "Inspect and clean them before evaluation."
    )

print("Dataset loaded successfully.")
print("Dataset shape:", df.shape)

# Remove rows with duplicate records, if any.
duplicate_count = int(df.duplicated().sum())
print("Duplicate rows:", duplicate_count)

if duplicate_count:
    df = df.drop_duplicates().reset_index(drop=True)
    print("Shape after duplicate removal:", df.shape)


# --------------------------------------------------
# 3. Separate features and target
# --------------------------------------------------

y = df["Disease"].astype(str)

# Duration is deliberately excluded to match the
# active model's documented 33-feature design.
excluded_columns = ["Disease", "duration_days"]

X = df.drop(
    columns=[
        column
        for column in excluded_columns
        if column in df.columns
    ]
)

if X.empty:
    raise ValueError("No input features found.")

class_counts = y.value_counts()

if len(class_counts) != 33:
    raise ValueError(
        f"Expected 33 disease classes, found {len(class_counts)}."
    )

if class_counts.min() < 2:
    raise ValueError(
        "Every disease needs at least two records "
        "for stratified train/test splitting."
    )

print("Disease classes:", len(class_counts))
print("Input features:", len(X.columns))
print("Records per disease:")
print(class_counts.to_string())


# --------------------------------------------------
# 4. Identify categorical and numeric columns
# --------------------------------------------------

categorical_columns = [
    column
    for column in [
        "Gender",
        "Blood Pressure",
        "Cholesterol Level",
    ]
    if column in X.columns
]

numeric_columns = [
    column
    for column in X.columns
    if column not in categorical_columns
]

# Ensure numerical features are actually numeric.
for column in numeric_columns:
    X[column] = pd.to_numeric(
        X[column],
        errors="raise"
    )

preprocessor = ColumnTransformer(
    transformers=[
        (
            "categorical",
            OneHotEncoder(handle_unknown="ignore"),
            categorical_columns,
        ),
        (
            "numeric",
            "passthrough",
            numeric_columns,
        ),
    ],
    remainder="drop",
)


# --------------------------------------------------
# 5. Split before model training
# --------------------------------------------------

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=TEST_SIZE,
    random_state=RANDOM_STATE,
    stratify=y,
)

print("\n===== DATA SPLIT =====")
print("Training records:", len(X_train))
print("Testing records:", len(X_test))


# --------------------------------------------------
# 6. Build and train evaluation model
# --------------------------------------------------

classifier = RandomForestClassifier(
    n_estimators=300,
    max_depth=20,
    min_samples_split=2,
    random_state=RANDOM_STATE,
    n_jobs=-1,
)

evaluation_pipeline = Pipeline(
    steps=[
        ("preprocessor", preprocessor),
        ("classifier", classifier),
    ]
)

print("\nTraining evaluation model...")

evaluation_pipeline.fit(X_train, y_train)

print("Training completed.")


# --------------------------------------------------
# 7. Evaluate on unseen test records
# --------------------------------------------------

probabilities = evaluation_pipeline.predict_proba(X_test)

classes = evaluation_pipeline.named_steps[
    "classifier"
].classes_

predictions = evaluation_pipeline.predict(X_test)

top1_accuracy = accuracy_score(
    y_test,
    predictions,
)

actual_values = y_test.to_numpy()

top_k_results = {}

for k in [1, 3, 5]:
    top_indices = np.argsort(
        probabilities,
        axis=1
    )[:, -k:]

    top_predictions = classes[top_indices]

    correct = [
        actual_values[i] in top_predictions[i]
        for i in range(len(actual_values))
    ]

    top_k_results[f"top_{k}_accuracy"] = float(
        np.mean(correct)
    )


precision, recall, f1, _ = (
    precision_recall_fscore_support(
        y_test,
        predictions,
        average="macro",
        zero_division=0,
    )
)

report = classification_report(
    y_test,
    predictions,
    labels=classes,
    output_dict=True,
    zero_division=0,
)

matrix = confusion_matrix(
    y_test,
    predictions,
    labels=classes,
)

confusion_df = pd.DataFrame(
    matrix,
    index=classes,
    columns=classes,
)

confusion_df.index.name = "Actual Disease"
confusion_df.to_csv(CONFUSION_OUTPUT)


# --------------------------------------------------
# 8. Save evaluation artifacts separately
# --------------------------------------------------

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

joblib.dump(
    evaluation_pipeline,
    MODEL_OUTPUT,
)

dataset_hash = hashlib.sha256(
    DATASET_PATH.read_bytes()
).hexdigest()

results = {
    "evaluation_type": (
        "Stratified held-out test evaluation"
    ),
    "dataset": DATASET_PATH.name,
    "dataset_sha256": dataset_hash,
    "dataset_records_after_duplicate_removal": int(len(df)),
    "disease_classes": int(len(class_counts)),
    "input_features": list(X.columns),
    "excluded_features": excluded_columns,
    "training_records": int(len(X_train)),
    "testing_records": int(len(X_test)),
    "test_size": TEST_SIZE,
    "random_state": RANDOM_STATE,
    "model": "RandomForestClassifier",
    "model_parameters": (
        evaluation_pipeline
        .named_steps["classifier"]
        .get_params()
    ),
    "top_k_accuracy": top_k_results,
    "top_1_accuracy": float(top1_accuracy),
    "macro_precision": float(precision),
    "macro_recall": float(recall),
    "macro_f1_score": float(f1),
    "classification_report": report,
    "limitations": [
        "Evaluation uses the supplied dataset only.",
        "Synthetic data performance does not establish "
        "real-world clinical accuracy.",
        "Model scores are not clinically validated "
        "disease probabilities.",
        "This evaluation model is separate from the "
        "active application prediction model.",
    ],
}

with open(
    REPORT_OUTPUT,
    "w",
    encoding="utf-8",
) as file:
    json.dump(
        results,
        file,
        indent=4,
    )


# --------------------------------------------------
# 9. Display results
# --------------------------------------------------

print("\n===== HELD-OUT TEST RESULTS =====")

print(f"Top-1 Accuracy: {top_k_results['top_1_accuracy']:.4f}")
print(f"Top-3 Accuracy: {top_k_results['top_3_accuracy']:.4f}")
print(f"Top-5 Accuracy: {top_k_results['top_5_accuracy']:.4f}")

print(f"Macro Precision: {precision:.4f}")
print(f"Macro Recall: {recall:.4f}")
print(f"Macro F1 Score: {f1:.4f}")

print("\n===== CLASSIFICATION REPORT =====")
print(
    classification_report(
        y_test,
        predictions,
        labels=classes,
        zero_division=0,
    )
)

print("\n===== FILES SAVED =====")
print("Evaluation model:", MODEL_OUTPUT)
print("Evaluation report:", REPORT_OUTPUT)
print("Confusion matrix:", CONFUSION_OUTPUT)

print("\nActive application model was NOT modified.")
print("Evaluation completed successfully.")
