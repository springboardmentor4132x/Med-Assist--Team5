# External Symptom-Disease Dataset Audit Report

## 1. Dataset Information

- Dataset name: Disease Prediction Using Machine Learning
- Source: Kaggle
- Source URL: https://www.kaggle.com/datasets/kaushil268/disease-prediction-using-machine-learning
- Download date: 06 December 2026
- Original archive: raw/archive (1).zip
- Extracted directory: raw/archive (1)/

## 2. Dataset Files

| File | Records | Columns |
|---|---:|---:|
| Training.csv | 4,920 | 134 originally |
| Testing.csv | 42 | 133 |

Training.csv contains one completely empty column named Unnamed: 133.
After excluding this column, the training dataset has 133 columns:
132 symptom features and one prognosis target.

Testing.csv has 133 columns:
132 symptom features and one prognosis target.

## 3. Verified Dataset Structure

- Symptom features: 132
- Training records: 4,920
- Testing records: 42
- Actual disease classes: 41
- Training records per disease: 120
- Target column: prognosis
- Symptom encoding: Binary (0 and 1)

The Kaggle description claims 42 disease classes. However, inspection of both downloaded CSV files found only 41 distinct disease labels.

## 4. Data Quality Audit

### Training Dataset

- Missing values after excluding the empty column: 0
- Exact duplicate rows: 4,616
- Unique complete rows: 304
- Unique symptom combinations: 304
- Symptom combinations with conflicting disease labels: 0
- Invalid symptom values: None

### Testing Dataset

- Missing values: 0
- Duplicate complete rows: 0
- Invalid symptom values: None
- Disease classes: 41

### Train-Test Overlap

- Testing records: 42
- Testing symptom combinations also found in training: 41
- Testing symptom combinations not found in training: 1

This substantial overlap limits the usefulness of the supplied testing set for independent performance evaluation.

## 5. Label Formatting Issues

Two disease labels contain trailing spaces in both files:

- "Diabetes "
- "Hypertension "

These are formatting inconsistencies. They should be normalized only in a separate processing copy, preserving the original files.

## 6. Dataset Limitations

1. The dataset description claims 42 diseases, but only 41 were found.
2. The training dataset contains 4,616 exact duplicate rows.
3. Only 304 unique symptom combinations exist in the training dataset.
4. Almost all testing symptom combinations also occur in training.
5. The testing dataset contains only 42 records.
6. Original clinical data provenance has not been established.
7. Clinical validation and suitability for real-world diagnosis have not been established.
8. Dataset license and reuse permissions must be verified before redistribution or deployment.

## 7. MedAssist AI Integration Status

Status: Inspected, extracted, and audited.

- Original ZIP preserved.
- Original Training.csv preserved.
- Original Testing.csv preserved.
- Existing MedAssist datasets unchanged.
- Existing trained ML models unchanged.
- No model retraining performed.
- No production prediction service integration performed.

This dataset is currently retained as a separate external benchmark candidate.

## 8. Recommendation

Do not replace the existing MedAssist disease prediction dataset or trained models with this dataset.

Before considering integration:

1. Verify the dataset license and original provenance.
2. Create a separate cleaned processing copy.
3. Map its 132 symptom features to MedAssist symptom terminology.
4. Review the 41 disease labels for compatibility.
5. Evaluate using a suitable independent validation strategy.
6. Document the limitations of any model evaluation.

## 9. Important Disclaimer

This is a dataset-quality audit, not a clinical validation study.

The dataset must not be treated as proof of diagnostic accuracy or used independently for medical diagnosis.

---
Report prepared: 06 December 2026
Project: MedAssist AI

## Duplicate Feature and Possible Target-Leakage Warning

Both Training.csv and Testing.csv contain two columns with the
same original header: `fluid_overload` (positions 45 and 117,
zero-based indexing).

Pandas automatically renames the second duplicate column to
`fluid_overload.1` when reading the files.

### Training.csv findings

- First column: all 4,920 values are 0.
- Second column: 4,806 values are 0 and 114 are 1.
- All 114 records with the second column equal to 1 are labelled
  `Alcoholic hepatitis`.

### Testing.csv findings

- First column: all 42 values are 0.
- Second column: 41 values are 0 and 1 is 1.
- The single record with the second column equal to 1 is labelled
  `Alcoholic hepatitis`.

### Assessment

This duplicate feature has a suspicious association with the target
label and may represent target leakage or a dataset construction
artifact. Its origin has not been established.

Do not interpret model performance using this feature as evidence
of reliable disease prediction. Do not silently delete, merge, or
rename the original columns. Any future experimental preprocessing
must preserve the raw source files and document the changes.

This is a dataset-quality warning, not clinical validation.
