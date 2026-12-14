# MedAssist AI – Module 5: Treatment Recommendation (Member 5)

## 1. Overview

Module 5 (**Treatment Recommendation**) converts existing **Module 3 (Disease Prediction)** and **Module 4 (Risk & Emergency Assessment)** outputs into structured, rule-based, non-diagnostic healthcare guidance organized into four sections:

1. **Healthcare Recommendations** (`healthcare`)
2. **Preventive Care Suggestions** (`preventive_care`)
3. **Lifestyle Advice** (`diet`, `physical_activity`, `sleep`, `general_wellness`)
4. **Follow-up Guidance** (`follow_up`)

> **Safety Notice:** MedAssist AI is an educational decision-support system. It does **not** perform automated medical diagnosis, prescribe medications, recommend medication dosages, or guarantee recovery.

---

## 2. Backend Architecture & Created / Modified Files

### Backend Services, Knowledge Base & Engine
- [recommendation_knowledge_base.py](file:///C:/Users/karthikeya/Desktop/sharath/module%205/backend/services/recommendation_knowledge_base.py)
  - Seeds and queries active (`is_active = True`), source-attributed guidance in `recommendation_knowledge_base` across `healthcare`, `preventive_care`, `lifestyle_diet`, `lifestyle_physical_activity`, `lifestyle_sleep`, `lifestyle_general_wellness`, and `follow_up`.
  - Uses verifiable public-health references (WHO, CDC, NHS, AHA, NIDDK, GINA, NIH/NINDS).
- [recommendation_engine.py](file:///C:/Users/karthikeya/Desktop/sharath/module%205/backend/services/recommendation_engine.py)
  - Modular rule-based engine combining Module 3 (`predicted_condition`, `prediction_confidence`, `confidence_score`, `top_predictions`, `symptoms`) and Module 4 (`risk_category`, `risk_score`, `severity_level`, `emergency_detected`, `emergency_level`, `matched_emergency_symptoms`) together with Member 1–4 domain services.
  - Enforces risk- and confidence-based rules:
    - **Low Risk:** Condition-matched & general healthcare guidance, preventive care, all four lifestyle subsections, and symptom-monitoring follow-up.
    - **Moderate Risk:** Emphasizes regular symptom monitoring, preventive care, cautious lifestyle pacing, and recommends scheduling a consultation with a healthcare professional.
    - **High Risk / Emergency:** Prioritizes immediate professional medical evaluation, clearly states automated recommendations are not sufficient, displays urgent follow-up guidance, and withholds routine lifestyle advice so warnings are never obscured.
    - **Uncertain Prediction:** Marks `is_confirmed: false` and `is_uncertain: true`, presents safe general guidance without claiming a confirmed disease, and recommends professional evaluation.
- [recommendation_service.py](file:///C:/Users/karthikeya/Desktop/sharath/module%205/backend/services/recommendation_service.py)
  - Enforces JWT user ownership on `PatientSymptom` and `RiskAssessment` records (never trusting any frontend-supplied `user_id`).
  - Integrates Module 3 (`predict_expanded_diseases`) and Module 4 (`RiskAssessment`, `EmergencyAssessment`, `evaluate_severity`, `identify_emergency_cases`, `calculate_risk_score`, `categorize_risk`) adapters when stored assessment IDs are passed.
  - Persists deduplicated recommendations into `user_recommendations` and `treatment_recommendation_sessions`.

### Database Models & Migration
- [models.py](file:///C:/Users/karthikeya/Desktop/sharath/module%205/backend/database/models.py)
  - Added `UserRecommendation` (`user_recommendations`): `id`, `user_id` (FK -> `users.id`), `assessment_id` (FK -> `patient_symptoms.id`), `risk_assessment_id` (FK -> `risk_assessments.id`), `recommendation_id` (FK -> `recommendation_knowledge_base.recommendation_id`), `recommendation_type`, `generated_at`, with `UniqueConstraint(user_id, assessment_id, recommendation_id)`.
  - Added `TreatmentRecommendationSession` (`treatment_recommendation_sessions`): stores per-assessment structured recommendation snapshots for history retrieval and Module 6 integration, with `UniqueConstraint(user_id, assessment_id)`.
- [migrate_recommendations.py](file:///C:/Users/karthikeya/Desktop/sharath/module%205/backend/database/migrate_recommendations.py)
  - Idempotent table creation script (`python -m backend.database.migrate_recommendations`).

### Schemas & FastAPI Routes
- [recommendations.py (schemas)](file:///C:/Users/karthikeya/Desktop/sharath/module%205/backend/schemas/recommendations.py)
- [recommendations.py (routes)](file:///C:/Users/karthikeya/Desktop/sharath/module%205/backend/routes/recommendations.py)

---

## 3. API Endpoints Reference

All endpoints require `Authorization: Bearer <access_token>`. Both `/recommendations/...` and `/api/recommendations/...` aliases are supported.

### 3.1 `POST /recommendations/generate`
Generates and persists recommendations for an assessment belonging to the authenticated user.

**Request Body (Assessment-ID mode):**
```json
{
  "assessment_id": 12
}
```
*(Also supports optional `prediction` and `risk_assessment` objects or the `{ patient, prediction, risk_assessment }` bundle format.)*

**Response (`200 OK`, Module 6-compatible contract):**
```json
{
  "assessment_id": 12,
  "risk_assessment_id": 8,
  "generated_at": "2026-12-14T14:50:00Z",
  "prediction": {
    "condition": "Hypertension",
    "canonical_condition": "Hypertension",
    "confidence": "Moderate",
    "confidence_score": 0.72,
    "is_confirmed": false,
    "is_uncertain": false,
    "uncertainty_notice": null,
    "top_predictions": [],
    "symptoms": ["headache", "dizziness"]
  },
  "risk_assessment": {
    "risk_level": "Moderate",
    "risk_category": "Moderate",
    "risk_score": 45.0,
    "severity_level": "Moderate",
    "emergency_detected": false,
    "emergency_level": "NONE",
    "matched_emergency_symptoms": [],
    "high_risk_warning": null
  },
  "recommendations": {
    "healthcare": [
      {
        "recommendation_id": 23,
        "condition_name": "Hypertension",
        "recommendation_type": "healthcare",
        "title": "Hypertension Guidance",
        "recommendation_text": "Arrange a healthcare professional review...",
        "relevance_reason": "Elevated blood pressure requires clinical confirmation and monitoring.",
        "source": "WHO - Hypertension Fact Sheet; NHS - High Blood Pressure",
        "is_active": true
      }
    ],
    "preventive_care": [],
    "lifestyle": {
      "diet": [],
      "physical_activity": [],
      "sleep": [],
      "general_wellness": []
    },
    "follow_up": []
  },
  "follow_up_summary": {
    "follow_up_required": true,
    "timeframe": "Arrange a healthcare review if symptoms persist or worsen.",
    "priority": "moderate"
  },
  "medical_disclaimer": "These recommendations provide preliminary healthcare guidance for educational purposes only and do not replace professional medical evaluation, diagnosis, or treatment."
}
```

### 3.2 `GET /recommendations/history`
Returns `{ "total": <int>, "history": [...] }` for the authenticated user, ordered newest first. Supports `?limit=50`.

### 3.3 `GET /recommendations/{assessment_id}`
Retrieves saved recommendations for `assessment_id` belonging to the authenticated user.
- `401 Unauthorized`: missing or invalid JWT
- `403 Forbidden`: assessment belongs to a different user
- `404 Not Found`: assessment or recommendation session does not exist
- `422 Unprocessable Entity`: non-positive or malformed `assessment_id`

---

## 4. Frontend Components & Integration

- [recommendationService.js](file:///C:/Users/karthikeya/Desktop/sharath/module%205/frontend/src/services/recommendationService.js) – Authenticated fetch client for `/recommendations/generate`, `/recommendations/{assessment_id}`, and `/recommendations/history`.
- [TreatmentRecommendations.jsx](file:///C:/Users/karthikeya/Desktop/sharath/module%205/frontend/src/pages/TreatmentRecommendations.jsx) & [TreatmentRecommendations.css](file:///C:/Users/karthikeya/Desktop/sharath/module%205/frontend/src/pages/TreatmentRecommendations.css) – Full Treatment Recommendations dashboard page (Header, Assessment Summary, Healthcare Recommendations, Preventive Care, Lifestyle Advice, Follow-up Guidance, Medical Disclaimer, Recommendation History, and Saved Assessments generator).
- Modular subcomponents in `frontend/src/components/recommendations/`:
  - [RecommendationCard.jsx](file:///C:/Users/karthikeya/Desktop/sharath/module%205/frontend/src/components/recommendations/RecommendationCard.jsx)
  - [HealthcareRecommendations.jsx](file:///C:/Users/karthikeya/Desktop/sharath/module%205/frontend/src/components/recommendations/HealthcareRecommendations.jsx)
  - [PreventiveCare.jsx](file:///C:/Users/karthikeya/Desktop/sharath/module%205/frontend/src/components/recommendations/PreventiveCare.jsx)
  - [LifestyleAdvice.jsx](file:///C:/Users/karthikeya/Desktop/sharath/module%205/frontend/src/components/recommendations/LifestyleAdvice.jsx)
  - [FollowUpGuidance.jsx](file:///C:/Users/karthikeya/Desktop/sharath/module%205/frontend/src/components/recommendations/FollowUpGuidance.jsx)
- Integrated into [App.jsx](file:///C:/Users/karthikeya/Desktop/sharath/module%205/frontend/src/App.jsx) (patient navbar link & saved record action button) and [PatientResults.jsx](file:///C:/Users/karthikeya/Desktop/sharath/module%205/frontend/src/components/PatientResults.jsx) (action button & Follow-up Guidance display).

---

## 5. Setup & Running Locally

1. **Create / update Module 5 database tables:**
   ```bash
   python -m backend.database.migrate_recommendations
   ```
2. **Start FastAPI backend** (ensure `backend/.env` has `DATABASE_URL` and `SECRET_KEY`, and `reportlab` is installed if loading `health_reports`):
   ```bash
   uvicorn backend.main:app --reload
   ```
3. **Start React frontend:**
   ```bash
   cd frontend
   npm install
   npm run dev
   ```
4. **Run Module 5 backend tests:**
   ```bash
   pytest backend/tests/test_recommendations_module5.py -v
   ```
5. **Import Postman collection:**
   See [MedAssist_Module5_Postman_Collection.json](file:///C:/Users/karthikeya/Desktop/sharath/module%205/docs/MedAssist_Module5_Postman_Collection.json).
