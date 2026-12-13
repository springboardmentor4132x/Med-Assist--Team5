# Module 5 – Component 2: Preventive Care Suggestions

Standalone workspace copy for **Module 5, Component 2 – Preventive Care Suggestions ONLY** in the MedAssist AI platform.

> **Strict Scope:** This implementation covers **only Preventive Care Suggestions**. It intentionally excludes Healthcare Recommendations, Lifestyle Advice, and Follow-up Guidance.

---

## Architecture & Integration

- **Backend Rule Engine & Knowledge Base:**
  - `module5/preventive_care_suggestions/backend/services/preventive_care_rules.py`
  - `module5/preventive_care_suggestions/backend/services/preventive_care_service.py`
  - `module5/preventive_care_suggestions/backend/schemas/preventive_care_schema.py`
  - `module5/preventive_care_suggestions/backend/routes/preventive_care.py`
- **Database Tables (`backend/database/models.py`):**
  - `recommendation_knowledge_base` (`recommendation_id`, `condition_name`, `recommendation_type='preventive_care'`, `recommendation_text`, `relevance_reason`, `source`, `is_active`)
  - `preventive_care_assessments` (`id`, `user_id`, `assessment_id`, `identified_concerns`, `prediction_status`, `emergency_detected`, `suggestions_json`, `status_message`, `created_at`)
- **Frontend UI:**
  - `module5/preventive_care_suggestions/frontend/components/PreventiveCarePanel.jsx`
  - `module5/preventive_care_suggestions/frontend/components/PreventiveCarePanel.css`

---

## API Endpoints

- `POST /api/preventive-care/generate` (Authenticated) — Evaluates available `assessment_id` (`PatientSymptom`), Module 3 prediction fields, and Module 4 emergency status (`EmergencyAssessment` / symptom rules) to generate and persist relevant `preventive_care` suggestions.
- `GET /api/preventive-care/{assessment_id}` (Authenticated) — Retrieves stored preventive care suggestions strictly for the owning user's assessment.
- `GET /api/preventive-care/knowledge-base` — Returns active `preventive_care` knowledge base entries and verified medical sources (`WHO`, `CDC`, `AHA`, `NIDDK`, `GINA`, `NINDS`).

---

## Medical Safety & Assumptions

- Module 3 (`POST /predict-diseases`) currently returns `"confidence_tier": "Experimental Model Score"` and does not persist predictions in PostgreSQL. Preventive Care Suggestions therefore accept explicit Module 3 context or an `assessment_id` (`patient_symptoms.id`), flag experimental/competing outputs as uncertain, and never treat predictions as confirmed diagnoses.
- Low / Moderate / High risk categories are not assumed from Module 4 because only Emergency Case Identification (`emergency_detected`, `emergency_level: "URGENT" | "NONE"`) is integrated.
- When emergency warning symptoms are detected, urgent medical attention takes priority and preventive suggestions are withheld from replacing emergency care.
- Unmapped diseases explicitly return an unmapped-condition notice rather than inventing unverified recommendations.

---

## Windows Setup & Running Instructions

All backend commands below assume PowerShell opened at `C:\INFOSYS\Med-Assist--Team5-module5`.

### 1. Create and Activate a Python Virtual Environment
```powershell
cd C:\INFOSYS\Med-Assist--Team5-module5
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 2. Install Backend Dependencies
```powershell
python -m pip install --upgrade pip
pip install -r backend\requirements.txt
```

### 3. Configure PostgreSQL & Backend Environment
1. Ensure PostgreSQL is running and create the database if it does not exist:
   ```sql
   CREATE DATABASE medassist_db;
   ```
2. Copy `backend\.env.example` to `backend\.env`:
   ```powershell
   Copy-Item backend\.env.example backend\.env
   ```
3. Edit `backend\.env` with your local `DATABASE_URL` and a secure random `SECRET_KEY`.

### 4. Initialize Database Tables & Apply `users.is_active` Migration
Create all SQLAlchemy tables:
```powershell
python -m backend.database.create_tables
```

If you are connecting to an older `medassist_db` database whose `users` table was created prior to the `is_active` column addition, run this migration once against PostgreSQL:
```sql
ALTER TABLE users ADD COLUMN IF NOT EXISTS is_active BOOLEAN NOT NULL DEFAULT TRUE;
```

### 5. Start the FastAPI Backend Server
```powershell
python -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```
- Backend URL: `http://127.0.0.1:8000`
- Interactive Swagger API Docs: `http://127.0.0.1:8000/docs`

### 6. Install & Start the React Frontend (New Terminal)
```powershell
cd C:\INFOSYS\Med-Assist--Team5-module5\frontend
npm install
npm run dev -- --port 5173
```
- Frontend URL: `http://localhost:5173/`

---

## Verification Commands

From `C:\INFOSYS\Med-Assist--Team5-module5` (with `.venv` active):

```powershell
# Run Module 5 Preventive Care Suggestions tests
pytest module5/preventive_care_suggestions/tests/test_preventive_care.py -v

# Run all integrated backend tests
pytest module5/preventive_care_suggestions/tests/test_preventive_care.py module4/emergency_case_identification/tests/test_emergency.py backend/tests/test_severity_evaluator.py -v
```

From `C:\INFOSYS\Med-Assist--Team5-module5\frontend`:
```powershell
npm run lint
npm run build
```
