# Module 6 – Patient Health Summary & History / Health Reports

Database-backed Patient Health Summary, Assessment History, and ReportLab PDF export for **MedAssist AI**.

---

## Architecture

- **Backend (`module6/health_reports/backend/`):**
  - `routes/health_reports.py`: FastAPI endpoints (`GET /health-reports/summary`, `GET /health-reports`, `POST /health-reports/generate`, `GET /health-reports/{report_id}`, `GET /health-reports/{report_id}/download`).
  - `schemas/health_report_schema.py`: Pydantic v2 response & request contracts.
  - `services/upstream_adapters.py`: Read-only adapters reading Modules 1–5 (`PatientProfile`, `PatientSymptom`, `RiskAssessment`, `EmergencyAssessment`, `PreventiveCareRecord`, plus preserved Module 3 prediction snapshot).
  - `services/health_report_service.py`: Enforces patient role + strict `user_id` ownership and prevents duplicate reports per `(user_id, assessment_id)`.
  - `services/pdf_generator.py`: Multi-page ReportLab PDF generator with mandatory medical disclaimer.
- **Database (`backend/database/models.py` & `migrate_health_reports.py`):**
  - `health_reports` table with foreign keys to `users.id`, `patient_symptoms.id`, `risk_assessments.id`, `emergency_assessments.id`, and `preventive_care_assessments.id`, plus `UniqueConstraint("user_id", "assessment_id")`.
- **Frontend (`module6/health_reports/frontend/components/`):**
  - `HealthSummaryPage.jsx` & `HealthSummaryPage.css`: Responsive Patient Health Summary, KPI cards, paginated Assessment History (latest-first), historical detail view, PDF download, and loading/empty/error states.

---

## Setup & Running (Windows)

```powershell
cd C:\INFOSYS\Med-Assist--Team5-module6
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt

# Configure backend\.env from backend\.env.example, then migrate tables:
python -m backend.database.migrate_health_reports

# Start FastAPI backend:
python -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

In a second terminal:
```powershell
cd C:\INFOSYS\Med-Assist--Team5-module6\frontend
npm install
npm run dev -- --port 5173
```

## Running Tests

```powershell
cd C:\INFOSYS\Med-Assist--Team5-module6
pytest module6/health_reports/tests/test_health_reports.py -v
```
