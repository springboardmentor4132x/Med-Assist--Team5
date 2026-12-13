# MedAssist AI — CDC BRFSS 2025 Variable Mapping

## Dataset information

- Source: CDC Behavioral Risk Factor Surveillance System (BRFSS)
- Dataset: LLCP2025.XPT
- Records: 356,158
- Variables: 283
- Codebook: codebook25_llcp-v2-508.html
- Dataset type: Population-level health surveillance data

## Verified health indicators

| Variable | Description | Verified interpretation |
|---|---|---|
| GENHLTH | General health | 1 Excellent, 2 Very good, 3 Good, 4 Fair, 5 Poor |
| BPHIGH6 | High blood pressure history | 1 Yes, 2 Pregnancy-only, 3 No, 4 Borderline/elevated |
| TOLDHI3 | High cholesterol history | 1 Yes, 2 No, 7 Don't know, 9 Refused |
| CVDINFR4 | Heart attack history | 1 Yes, 2 No, 7 Don't know, 9 Refused |
| CVDSTRK3 | Stroke history | 1 Yes, 2 No, 7 Don't know, 9 Refused |
| DIABETE4 | Diabetes history | 1 Yes, 2 Pregnancy-only, 3 No, 4 Prediabetes/borderline |
| SMOKE100 | Smoked at least 100 cigarettes | 1 Yes, 2 No, 7 Don't know, 9 Refused |
| EXERANY2 | Physical activity in past 30 days | 1 Yes, 2 No, 7 Don't know, 9 Refused |
| SLEPTIM1 | Sleep hours per 24-hour period | 1–24 hours, 77 Don't know, 99 Refused |
| _AGE_G | Imputed age category | Six age groups; consult codebook for all boundaries |
| _BMI5 | Computed BMI | Stored with two implied decimal places; divide by 100 |
| _LLCPWT | Final survey weight | Raking-derived final landline and cell-phone respondent weight |

## Data handling rules

1. Preserve the original XPT dataset.
2. Do not interpret refused, don't-know, blank or missing values as No.
3. Verify all special response codes against the official codebook before analysis.
4. Apply the appropriate survey weight (_LLCPWT) for population-level weighted estimates.
5. Keep BRFSS population data separate from individual patient records.
6. Do not use BRFSS survey responses as direct clinical diagnoses.
7. Do not interpret population associations as proof of causation.
8. Do not merge BRFSS into the existing disease prediction training dataset without a separately reviewed methodology.

## Intended MedAssist use

Potential use: population-level health-risk summaries and analytics.

Not intended use: direct diagnosis, individual patient prediction, or treatment recommendations.

## Verification status

- XPT file extracted and readable.
- Full record count verified.
- Official codebook extracted.
- Main health indicator definitions inspected.
- Exact final survey weight _LLCPWT confirmed.
- Population analytics integration: pending.
