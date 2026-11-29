# Module 4: Emergency Case Identification

Dedicated **Emergency Case Identification** component for the **MedAssist AI – Medical Symptom Analysis and Disease Prediction System**.

> **Scope Boundary:** This module is strictly limited to rule-based **Emergency Case Identification**. It does **not** implement Severity Evaluation, Health Risk Calculation, Risk Score Generation, or Risk Categorization.

---

## Folder Structure

```text
module4/
  emergency_case_identification/
    backend/
      services/
        emergency_identifier.py   # Documented red-flag rules, validation, matching logic
      schemas/
        emergency_schema.py       # Pydantic v2 request/response/history schemas
      routes/
        emergency.py              # FastAPI router (/api/emergency/*)
    frontend/
      components/
        EmergencyCheck.jsx        # Dedicated Emergency Check screen
        EmergencyAlertBanner.jsx  # Prominent urgent / neutral screening result banner
        EmergencyCheck.css        # Responsive styles matching MedAssist AI theme
    tests/
      test_emergency.py           # Pytest suite (Test Cases 1-8 + persistence/auth)
    README.md
```

---

## Features & Safety Principles

- **Independent Rule-Based Screening:** Evaluates reported symptoms against 12 documented clinical warning rules before any ML prediction runs (`predict_outcome` is never waited on).
- **Core Warning Symptoms Covered:**
  - Severe difficulty breathing (`EMG-RESP-01`)
  - Severe chest pain (`EMG-CARD-01`)
  - Loss of consciousness (`EMG-NEUR-01`)
  - Sudden facial drooping (`EMG-STRK-01`)
  - Sudden difficulty speaking (`EMG-STRK-02`)
  - Severe uncontrolled bleeding (`EMG-HEMO-01`)
  - Plus additional medically reviewed warning indicators (seizures, one-sided weakness, anaphylaxis/throat swelling, coughing/vomiting blood, cyanosis, thunderclap headache).
- **Safe Non-Emergency Handling:** When no warning rule triggers, returns a neutral screening notice (`"No predefined emergency warning symptoms were identified. This does not rule out a medical emergency."`) without falsely guaranteeing safety.
- **Database Integration:** Persists screening records in PostgreSQL table `emergency_assessments` (`backend/database/models.py`) linked to `users.id` and optional `patient_symptoms.id`.

---

## API Endpoints

Mounted by `backend/main.py`:

- `POST /api/emergency/identify` — Evaluates `{"symptoms": [...]}` and persists the screening record.
- `GET /api/emergency/rules` — Returns the documented clinical warning rules list.
- `GET /api/emergency/history` — Returns authenticated user's recent emergency screening records (requires Bearer JWT).

---

## Running Tests

From the `Med-Assist--Team5` repository root:

```bash
pytest module4/emergency_case_identification/tests/test_emergency.py -v
```
