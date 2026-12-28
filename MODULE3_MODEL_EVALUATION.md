# MODULE 3 – EXPANDED DISEASE PREDICTION AND MODEL EVALUATION

## 1. Module Overview

Module 3 of MedAssist AI implements an expanded disease prediction system using a Machine Learning classification algorithm.

The module analyzes patient-reported symptoms and basic profile information to generate a ranked list of possible disease categories.

The system is designed as an educational healthcare decision-support prototype. Its predictions are not medical diagnoses.

## 2. Objectives

- Predict possible diseases from reported symptoms.
- Support 33 disease categories.
- Process 24 symptom-related input features.
- Consider patient age, gender, blood pressure, and cholesterol level.
- Generate the top three ranked predictions.
- Provide explanatory information for predicted conditions.
- Display appropriate educational and medical safety disclaimers.

## 3. Dataset Description

Dataset file:

`dataset/expanded_symptom_disease_dataset.csv`

| Attribute | Value |
|---|---:|
| Total records | 1,320 |
| Disease categories | 33 |
| Records per category | 40 |
| Total columns | 30 |
| Symptom features | 24 |
| Patient profile fields | 4 |
| Target column | Disease |

The dataset contains symptom indicators and patient profile information.

The `duration_days` column is excluded from the evaluated model inputs.

**Dataset limitation:** The evaluation uses the supplied dataset. Its synthetic-data performance does not establish real-world clinical accuracy.

## 4. Machine Learning Algorithm

The prediction system uses the Random Forest Classification algorithm.

The verified active application model has the following properties:

| Parameter | Value |
|---|---|
| Algorithm | Random Forest Classifier |
| Number of estimators | 300 |
| Maximum depth | 20 |
| Supported disease classes | 33 |
| Input features | 33 |
| Probability ranking | predict_proba() |

Random Forest combines multiple decision trees to produce classification results.

The model's output scores are used to rank possible disease categories.

These scores are experimental model scores, not clinically validated probabilities.

## 5. Input Features

The prediction system uses:

### Symptom features

24 symptom indicators, including:

- Fever and chills
- Fatigue and weakness
- Sore throat
- Headache
- Muscle and joint aches
- Skin rash
- Swollen lymph nodes
- Night sweats
- Cough
- Difficulty breathing
- Chest pain
- Wheezing
- Nausea and vomiting
- Diarrhea
- Abdominal pain
- Loss of appetite
- Unexplained weight loss
- Dizziness
- Stiff neck
- Joint swelling
- Painful urination
- Urinary urgency
- Itching
- Mouth ulcers

### Patient profile features

- Age
- Gender
- Blood pressure category
- Cholesterol category

Categorical variables are represented through encoded features.

## 6. Prediction Workflow

1. Patient enters basic profile information.
2. Patient selects applicable symptoms.
3. The system converts the input into the expected feature representation.
4. The trained Random Forest model processes the input.
5. The model generates prediction scores.
6. The system ranks possible disease categories.
7. The top three predictions are selected.
8. The system generates explanatory information.
9. Results are displayed with an educational disclaimer.

## 7. Model Evaluation Methodology

A separate evaluation pipeline was created to measure performance using a stratified train-test split.

| Evaluation parameter | Value |
|---|---|
| Evaluation method | Stratified train-test split |
| Random state | 42 |
| Training percentage | 80% |
| Testing percentage | 20% |
| Training records | 1,056 |
| Testing records | 264 |
| Disease categories | 33 |

Duplicate rows were checked before evaluation. No duplicate records were found.

The evaluation pipeline was trained separately from the active application model.

## 8. Evaluation Results

### Top-K Accuracy

| Metric | Result |
|---|---:|
| Top-1 accuracy | 77.27% |
| Top-3 accuracy | 94.32% |
| Top-5 accuracy | 97.35% |

### Macro-Averaged Metrics

| Metric | Result |
|---|---:|
| Macro precision | 78.68% |
| Macro recall | 77.27% |
| Macro F1-score | 76.54% |

The evaluation produced:

- Correct predictions: 204
- Incorrect predictions: 60
- Total test records: 264

These results describe the separate evaluation pipeline on the supplied dataset. They must not be presented as measured performance of the active application model.

## 9. Confusion Matrix Analysis

A 33 × 33 confusion matrix was generated to analyze classification errors.

Some observed classification errors included:

- Hypertension classified as Stroke: 4 cases.
- Stroke classified as Hypertension: 3 cases.
- Asthma classified as COPD: 3 cases.

These errors demonstrate that symptom patterns can overlap across disease categories.

In particular, the prototype must never be used to rule out stroke or determine whether emergency care is necessary.

## 10. Explainability and Result Presentation

The application includes a clinical explanation service that provides:

- Explanations based on reported symptoms.
- Additional educational notes where applicable.
- Recommended discussion with a qualified healthcare professional.
- An indication that prediction scores are experimental.
- Safety guidance for severe, sudden, or worsening symptoms.

The system does not independently establish diagnosis, treatment, or clinical urgency.

## 11. Limitations

1. The dataset is limited to the supplied records.
2. Synthetic-data evaluation does not establish clinical accuracy.
3. The evaluation model is separate from the active application model.
4. The active model's original training provenance has not yet been independently verified.
5. Model scores are not calibrated clinical probabilities.
6. The system cannot replace medical professionals or diagnostic tests.
7. Similar symptoms across diseases may result in incorrect predictions.
8. The model has not been established as clinically validated.

## 12. Generated Evaluation Artifacts

The following files are generated by the evaluation script:

| File | Purpose |
|---|---|
| `backend/services/evaluate_expanded_model.py` | Reproducible evaluation script |
| `ml_models/expanded_disease_evaluation_model.pkl` | Separately trained evaluation model |
| `ml_models/expanded_disease_evaluation_report.json` | Evaluation metrics and methodology |
| `ml_models/expanded_disease_confusion_matrix.csv` | Confusion matrix |

The active application model remains:

`ml_models/expanded_disease_model.pkl`

The evaluation script does not overwrite this active model.

## 13. Conclusion

Module 3 implements an expanded disease prediction workflow using Random Forest classification, symptom processing, patient profile features, ranked predictions, and explanatory information.

A separate evaluation experiment produced a Top-1 accuracy of 77.27%, Top-3 accuracy of 94.32%, and Top-5 accuracy of 97.35% on a stratified held-out portion of the supplied dataset.

These are experimental benchmark results and are not evidence of clinical accuracy or the measured performance of the active application model.

The module provides an educational demonstration of machine learning-based disease classification while emphasizing the importance of medical professional assessment.

---

**Project:** MedAssist AI – AI-Powered Medical Symptom Analysis and Disease Prediction Intelligence Platform

**Module:** Module 3 – Expanded Disease Prediction

**Documentation status:** Evaluation documented; active-model training provenance and clinical validation remain outstanding.



## 14. Active Model Training Provenance Audit

An investigation was conducted to identify the original training script and dataset used to create the active expanded disease prediction model.

The existing `backend/services/train_model.py` script was inspected and found to train a separate binary classification model using `dataset/cleaned_disease_dataset.csv`.

The script uses:
- Random Forest Classifier
- 100 estimators
- Two target classes: Negative and Positive
- Output file: `ml_models/random_forest_model.pkl`

Inspection of the saved binary model confirmed two classes and 17 encoded input features.

The active expanded model, `ml_models/expanded_disease_model.pkl`, is different. It contains 33 disease classes, 33 input features, and 300 decision trees.

The original training script and dataset provenance for the active expanded model have not yet been independently established.

Therefore, the existing binary training script must not be presented as the training source for the active expanded model.

**Audit conclusion:** Active model architecture and metadata are verified. Original training provenance and exact training reproducibility remain outstanding.