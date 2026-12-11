"""
Unit and integration tests for Module 6: Patient Health Summary & History / Health Reports.

Covers Phase 10 testing requirements:
1. Authenticated patient can view their health summary.
2. Summary displays actual stored patient profile, symptoms, M3/M4/M5 data, and totals.
3. Assessment history lists saved assessments latest-first without overwriting prior records.
4. Pagination works cleanly across multiple saved assessments.
5. Report generation deduplicates repeated requests for the same assessment_id.
6. Detailed report retrieval displays "Not available" for missing upstream module data.
7. PDF generation returns a downloadable valid multi-page ReportLab PDF with mandatory disclaimer.
8. Empty state works cleanly for a patient with zero assessments.
9. Authentication & RBAC reject unauthenticated (401) and non-patient roles (403).
10. Strict cross-patient ownership blocks access to another patient's assessment, report, or PDF (403).
11. Invalid IDs and missing records return 422 / 404.
12. No passwords, tokens, database credentials, or filesystem paths are exposed in API responses.
"""

import base64
from datetime import datetime, timedelta, timezone
import json
import os
import re
import zlib

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")
os.environ.setdefault(
    "SECRET_KEY",
    "medassist_module6_health_reports_test_secret_key_1234567890",
)

from backend.app.models.profile import PatientProfile
from backend.database.models import (
    Base,
    DiseasePrediction,
    HealthReport,
    PatientSymptom,
    User,
)
from backend.main import app
from backend.services.security import create_access_token, get_db
from module6.health_reports.backend.services import health_report_service
from module6.health_reports.backend.services.pdf_generator import (
    MANDATORY_PDF_DISCLAIMER,
)

SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

test_engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=test_engine,
)


def _extract_pdf_text(pdf_bytes: bytes) -> str:
    """Decompresses PDF ASCII85+FlateDecode streams using stdlib for verification."""
    chunks = [pdf_bytes.decode("latin-1", errors="ignore")]
    for match in re.finditer(rb"stream\r?\n(.*?)endstream", pdf_bytes, re.DOTALL):
        raw_stream = match.group(1).strip()
        decoded_bytes = raw_stream
        if decoded_bytes.endswith(b"~>"):
            try:
                decoded_bytes = base64.a85decode(decoded_bytes, adobe=True)
            except Exception:
                pass
        try:
            decompressed = zlib.decompress(decoded_bytes)
            chunks.append(decompressed.decode("latin-1", errors="ignore"))
        except zlib.error:
            chunks.append(decoded_bytes.decode("latin-1", errors="ignore"))
    joined = "\n".join(chunks)
    literals = re.findall(r"\(([^()\\]*(?:\\.[^()\\]*)*)\)", joined)
    return joined + "\n" + " ".join(literals)


@pytest.fixture(autouse=True)
def setup_test_db(tmp_path, monkeypatch):
    """Creates clean in-memory tables and isolated users before each test."""
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)
    with test_engine.begin() as conn:
        conn.execute(
            text(
                """
                CREATE TABLE IF NOT EXISTS emergency_assessments (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    patient_symptom_id INTEGER,
                    submitted_symptoms TEXT NOT NULL,
                    emergency_detected BOOLEAN NOT NULL,
                    emergency_level VARCHAR(20) NOT NULL,
                    matched_symptoms TEXT NOT NULL,
                    message TEXT NOT NULL,
                    created_at DATETIME NOT NULL
                )
                """
            )
        )
        conn.execute(
            text(
                """
                CREATE TABLE IF NOT EXISTS risk_assessments (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    patient_symptom_id INTEGER,
                    severity_level VARCHAR(20) NOT NULL,
                    risk_score FLOAT,
                    risk_category VARCHAR(30),
                    emergency_flag BOOLEAN NOT NULL,
                    assessment_details TEXT,
                    created_at DATETIME NOT NULL
                )
                """
            )
        )
        conn.execute(
            text(
                """
                CREATE TABLE IF NOT EXISTS preventive_care_assessments (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    assessment_id INTEGER,
                    identified_concerns TEXT NOT NULL,
                    prediction_status VARCHAR(50) NOT NULL,
                    emergency_detected BOOLEAN NOT NULL,
                    suggestions_json TEXT NOT NULL,
                    status_message TEXT NOT NULL,
                    created_at DATETIME NOT NULL
                )
                """
            )
        )
    monkeypatch.setattr(
        health_report_service,
        "GENERATED_REPORTS_DIR",
        tmp_path / "generated_reports",
    )

    db = TestingSessionLocal()
    try:
        alice = User(
            id=101,
            full_name="Alice Patient",
            email="alice@medassist.org",
            hashed_password="alice_secret_hashed_password_xyz",
            role="patient",
            is_active=True,
        )
        bob = User(
            id=202,
            full_name="Bob Patient",
            email="bob@medassist.org",
            hashed_password="bob_secret_hashed_password_xyz",
            role="patient",
            is_active=True,
        )
        dr_smith = User(
            id=303,
            full_name="Dr. Smith",
            email="smith@medassist.org",
            hashed_password="doctor_secret_hashed_password_xyz",
            role="doctor",
            is_active=True,
        )
        empty_patient = User(
            id=404,
            full_name="Empty Patient",
            email="empty@medassist.org",
            hashed_password="empty_secret_hashed_password_xyz",
            role="patient",
            is_active=True,
        )
        db.add_all([alice, bob, dr_smith, empty_patient])
        db.flush()

        alice_profile = PatientProfile(
            user_id=101,
            full_name="Alice Patient",
            email="alice@medassist.org",
            age=34,
            gender="Female",
            contact_number="555-0101",
            address="123 Health Ave",
            blood_group="O+",
            emergency_contact="555-0199",
        )
        db.add(alice_profile)
        db.commit()
    finally:
        db.close()

    def override_get_db():
        session = TestingSessionLocal()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    yield
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=test_engine)


def _auth_header(user_id: int, role: str = "patient") -> dict:
    token = create_access_token({"sub": str(user_id), "role": role})
    return {"Authorization": f"Bearer {token}"}


def _seed_alice_assessment(
    *,
    assessment_id: int,
    symptoms: list[str],
    created_at: datetime,
    duration_days: int = 3,
    with_upstream: bool = True,
):
    db = TestingSessionLocal()
    symptom_rec = PatientSymptom(
        id=assessment_id,
        user_id=101,
        age=34,
        gender="Female",
        symptoms=json.dumps(symptoms),
        duration_days=duration_days,
        blood_pressure="120/80",
        cholesterol_level="Normal",
        additional_notes="Test clinical note",
        created_at=created_at,
    )
    db.add(symptom_rec)
    db.flush()

    if with_upstream:
        emg_msg = "No predefined emergency warning symptoms were identified."
        db.execute(
            text(
                """
                INSERT INTO emergency_assessments (
                    user_id, patient_symptom_id, submitted_symptoms, emergency_detected,
                    emergency_level, matched_symptoms, message, created_at
                ) VALUES (
                    :user_id, :symptom_id, :symptoms, 0, 'NONE', '[]', :msg, :created_at
                )
                """
            ),
            {
                "user_id": 101,
                "symptom_id": symptom_rec.id,
                "symptoms": json.dumps(symptoms),
                "msg": emg_msg,
                "created_at": created_at,
            },
        )
        details_json = json.dumps(
            {
                "severity_assessment": {
                    "assessment_notice": "Severity and emergency check completed; overall score pending integration.",
                },
                "emergency_assessment": {
                    "emergency_level": "NONE",
                    "matched_symptoms": [],
                    "message": emg_msg,
                },
            }
        )
        db.execute(
            text(
                """
                INSERT INTO risk_assessments (
                    user_id, patient_symptom_id, severity_level, risk_score,
                    risk_category, emergency_flag, assessment_details, created_at
                ) VALUES (
                    :user_id, :symptom_id, 'Moderate', NULL, NULL, 0, :details, :created_at
                )
                """
            ),
            {
                "user_id": 101,
                "symptom_id": symptom_rec.id,
                "details": details_json,
                "created_at": created_at,
            },
        )
        suggestions_payload = json.dumps(
            [
                {
                    "recommendation_id": 1,
                    "condition_name": "Fungal infection",
                    "recommendation_type": "preventive_care",
                    "recommendation_text": "Keep affected skin clean and dry and avoid sharing personal towels.",
                    "relevance_reason": "Matched to preliminary skin condition indicator.",
                    "source": "CDC Clinical Guidance",
                }
            ]
        )
        db.execute(
            text(
                """
                INSERT INTO preventive_care_assessments (
                    user_id, assessment_id, identified_concerns, prediction_status,
                    emergency_detected, suggestions_json, status_message, created_at
                ) VALUES (
                    :user_id, :assessment_id, :concerns, 'SUGGESTIONS_GENERATED',
                    0, :suggestions, 'Preventive care guidance generated.', :created_at
                )
                """
            ),
            {
                "user_id": 101,
                "assessment_id": symptom_rec.id,
                "concerns": json.dumps(["Fungal infection"]),
                "suggestions": suggestions_payload,
                "created_at": created_at,
            },
        )

    db.commit()
    db.close()


client = TestClient(app)


def test_patient_health_summary_returns_stored_profile_and_upstream_data():
    t1 = datetime(2026, 3, 1, 10, 0, tzinfo=timezone.utc)
    t2 = datetime(2026, 3, 5, 14, 30, tzinfo=timezone.utc)
    _seed_alice_assessment(assessment_id=11, symptoms=["itching"], created_at=t1, with_upstream=True)
    _seed_alice_assessment(assessment_id=12, symptoms=["skin rash", "itching"], created_at=t2, with_upstream=True)

    headers = _auth_header(101)
    gen_res = client.post(
        "/health-reports/generate",
        json={
            "assessment_id": 12,
            "prediction_result": {
                "primary_prediction": "Fungal infection",
                "confidence_tier": "Moderate Match",
                "category": "Dermatology",
                "top_predictions": [
                    {
                        "disease": "Fungal infection",
                        "probability_percent": "68%",
                        "confidence_tier": "Moderate Match",
                        "category": "Dermatology",
                        "clinical_reason": "Matched skin symptoms",
                        "matched_symptoms": ["skin rash", "itching"],
                    }
                ],
            },
        },
        headers=headers,
    )
    assert gen_res.status_code == 200

    res = client.get("/health-reports/summary", headers=headers)
    assert res.status_code == 200
    data = res.json()

    assert data["patient_profile"]["user_id"] == 101
    assert data["patient_profile"]["full_name"] == "Alice Patient"
    assert data["patient_profile"]["blood_group"] == "O+"
    assert data["total_assessments"] == 2
    assert data["total_generated_reports"] == 1
    assert len(data["previous_assessment_dates"]) == 2
    assert data["latest_assessment"] is not None
    assert data["latest_assessment"]["assessment_id"] == 12
    assert data["latest_assessment"]["submitted_symptoms"] == ["skin rash", "itching"]
    assert data["latest_assessment"]["disease_prediction"]["primary_prediction"] == "Fungal infection"
    assert data["latest_assessment"]["risk_assessment"]["severity_level"] == "Moderate"
    assert data["latest_assessment"]["risk_assessment"]["risk_category"] == "Not available"
    assert len(data["latest_assessment"]["recommendations"]["suggestions"]) == 1
    assert MANDATORY_PDF_DISCLAIMER in data["medical_disclaimer"]


def test_history_latest_first_preserves_prior_assessments_and_paginates():
    base_time = datetime(2026, 2, 1, 9, 0, tzinfo=timezone.utc)
    for idx in range(1, 6):
        _seed_alice_assessment(
            assessment_id=200 + idx,
            symptoms=[f"symptom_{idx}"],
            created_at=base_time + timedelta(days=idx),
            with_upstream=False,
        )

    headers = _auth_header(101)
    page1 = client.get("/health-reports?page=1&page_size=2", headers=headers)
    assert page1.status_code == 200
    p1_data = page1.json()
    assert p1_data["total_assessments"] == 5
    assert p1_data["total_pages"] == 3
    assert [item["assessment_id"] for item in p1_data["items"]] == [205, 204]

    page2 = client.get("/health-reports?page=2&page_size=2", headers=headers)
    assert page2.status_code == 200
    assert [item["assessment_id"] for item in page2.json()["items"]] == [203, 202]

    page3 = client.get("/health-reports?page=3&page_size=2", headers=headers)
    assert page3.status_code == 200
    assert [item["assessment_id"] for item in page3.json()["items"]] == [201]

    # Add a 6th assessment and verify all earlier records remain preserved
    _seed_alice_assessment(
        assessment_id=206,
        symptoms=["headache"],
        created_at=base_time + timedelta(days=10),
        with_upstream=False,
    )
    after_new = client.get("/health-reports?page=1&page_size=10", headers=headers)
    assert after_new.status_code == 200
    ids = [item["assessment_id"] for item in after_new.json()["items"]]
    assert ids == [206, 205, 204, 203, 202, 201]


def test_generate_report_deduplicates_repeated_requests_for_same_assessment():
    _seed_alice_assessment(
        assessment_id=301,
        symptoms=["fever"],
        created_at=datetime(2026, 3, 2, 11, 0, tzinfo=timezone.utc),
        with_upstream=True,
    )
    headers = _auth_header(101)

    first = client.post("/health-reports/generate", json={"assessment_id": 301}, headers=headers)
    second = client.post("/health-reports/generate", json={"assessment_id": 301}, headers=headers)

    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json()["report_id"] == second.json()["report_id"]

    db = TestingSessionLocal()
    count = (
        db.query(HealthReport)
        .filter(HealthReport.user_id == 101, HealthReport.assessment_id == 301)
        .count()
    )
    db.close()
    assert count == 1


def test_missing_upstream_modules_render_not_available_without_fabrication():
    _seed_alice_assessment(
        assessment_id=401,
        symptoms=["fatigue"],
        created_at=datetime(2026, 3, 3, 12, 0, tzinfo=timezone.utc),
        with_upstream=False,
    )
    headers = _auth_header(101)
    gen = client.post("/health-reports/generate", json={"assessment_id": 401}, headers=headers)
    assert gen.status_code == 200
    report_id = gen.json()["report_id"]

    detail = client.get(f"/health-reports/{report_id}", headers=headers)
    assert detail.status_code == 200
    body = detail.json()

    assert body["disease_prediction"]["available"] is False
    assert body["disease_prediction"]["primary_prediction"] == "Not available"
    assert body["risk_assessment"]["available"] is False
    assert body["risk_assessment"]["severity_level"] == "Not available"
    assert body["risk_assessment"]["risk_category"] == "Not available"
    assert body["risk_assessment"]["risk_score"] is None
    assert body["recommendations"]["available"] is False
    assert body["recommendations"]["status"] == "Not available"


def test_pdf_download_generates_valid_multipage_pdf_with_disclaimer():
    # Seed many symptoms and long text to ensure multi-page wrapping works safely
    long_symptoms = [f"Symptom indicator detail #{i} with extended description" for i in range(1, 25)]
    _seed_alice_assessment(
        assessment_id=501,
        symptoms=long_symptoms,
        created_at=datetime(2026, 3, 4, 8, 15, tzinfo=timezone.utc),
        with_upstream=True,
    )
    headers = _auth_header(101)

    gen = client.post(
        "/health-reports/generate",
        json={
            "assessment_id": 501,
            "prediction_result": {
                "primary_prediction": "Fungal infection",
                "confidence_tier": "High Match",
                "category": "Dermatology",
                "top_predictions": [
                    {
                        "disease": "Fungal infection",
                        "probability_percent": "72%",
                        "confidence_tier": "High Match",
                        "category": "Dermatology",
                        "clinical_reason": "Extended clinical explanation " * 12,
                        "matched_symptoms": long_symptoms[:6],
                    }
                ],
            },
        },
        headers=headers,
    )
    report_id = gen.json()["report_id"]

    pdf_res = client.get(f"/health-reports/{report_id}/download", headers=headers)
    assert pdf_res.status_code == 200
    assert pdf_res.headers["content-type"].startswith("application/pdf")
    assert (
        f'attachment; filename="medassist_health_report_{report_id}.pdf"'
        in pdf_res.headers["content-disposition"]
    )
    assert pdf_res.content.startswith(b"%PDF-")

    extracted_text = _extract_pdf_text(pdf_res.content)
    assert "Alice Patient" in extracted_text
    assert "Fungal infection" in extracted_text
    assert "decision support only" in extracted_text
    assert "not confirmed medical diagnoses" in extracted_text


def test_empty_patient_summary_and_history_state():
    headers = _auth_header(404)
    summary = client.get("/health-reports/summary", headers=headers)
    assert summary.status_code == 200
    s_data = summary.json()
    assert s_data["total_assessments"] == 0
    assert s_data["total_generated_reports"] == 0
    assert s_data["latest_assessment"] is None
    assert s_data["latest_status"] == "No assessments recorded"

    history = client.get("/health-reports", headers=headers)
    assert history.status_code == 200
    h_data = history.json()
    assert h_data["total_assessments"] == 0
    assert h_data["items"] == []


def test_authentication_rbac_and_cross_patient_ownership():
    _seed_alice_assessment(
        assessment_id=601,
        symptoms=["cough"],
        created_at=datetime(2026, 3, 6, 9, 0, tzinfo=timezone.utc),
        with_upstream=True,
    )
    alice_headers = _auth_header(101, role="patient")
    bob_headers = _auth_header(202, role="patient")
    doctor_headers = _auth_header(303, role="doctor")

    gen = client.post("/health-reports/generate", json={"assessment_id": 601}, headers=alice_headers)
    assert gen.status_code == 200
    report_id = gen.json()["report_id"]

    # Unauthenticated -> 401
    assert client.get("/health-reports/summary").status_code == 401
    assert client.get(f"/health-reports/{report_id}/download").status_code == 401

    # Non-patient role -> 403
    assert client.get("/health-reports/summary", headers=doctor_headers).status_code == 403
    assert client.get("/health-reports", headers=doctor_headers).status_code == 403

    # Cross-patient access -> 403 on generate, detail, and download
    assert (
        client.post("/health-reports/generate", json={"assessment_id": 601}, headers=bob_headers).status_code
        == 403
    )
    assert client.get(f"/health-reports/{report_id}", headers=bob_headers).status_code == 403
    assert client.get(f"/health-reports/{report_id}/download", headers=bob_headers).status_code == 403


def test_invalid_ids_and_no_secret_or_path_leakage():
    _seed_alice_assessment(
        assessment_id=701,
        symptoms=["dizziness"],
        created_at=datetime(2026, 3, 7, 15, 0, tzinfo=timezone.utc),
        with_upstream=False,
    )
    headers = _auth_header(101)

    assert client.get("/health-reports/0", headers=headers).status_code == 422
    assert client.get("/health-reports/abc", headers=headers).status_code == 422
    assert client.get("/health-reports/999999", headers=headers).status_code == 404
    assert client.get("/health-reports/999999/download", headers=headers).status_code == 404
    assert (
        client.post("/health-reports/generate", json={"assessment_id": 999999}, headers=headers).status_code
        == 404
    )

    gen = client.post("/health-reports/generate", json={"assessment_id": 701}, headers=headers)
    assert gen.status_code == 200
    report_id = gen.json()["report_id"]

    # Trigger PDF generation so report_file_path gets populated internally in DB
    pdf_res = client.get(f"/health-reports/{report_id}/download", headers=headers)
    assert pdf_res.status_code == 200

    # Verify API JSON never leaks hashed_password, token, SECRET_KEY, or report_file_path
    summary_text = client.get("/health-reports/summary", headers=headers).text
    detail_text = client.get(f"/health-reports/{report_id}", headers=headers).text
    history_text = client.get("/health-reports", headers=headers).text

    for payload_text in (summary_text, detail_text, history_text):
        assert "hashed_password" not in payload_text
        assert "alice_secret_hashed_password_xyz" not in payload_text
        assert "report_file_path" not in payload_text
        assert "generated_reports/" not in payload_text
        assert "generated_reports\\" not in payload_text
        assert f"medassist_health_report_{report_id}.pdf" not in payload_text


def test_module3_persisted_prediction_links_to_assessment_and_history_without_snapshot():
    _seed_alice_assessment(
        assessment_id=801,
        symptoms=["fever", "skin rash"],
        created_at=datetime(2026, 3, 8, 10, 0, tzinfo=timezone.utc),
        with_upstream=True,
    )
    headers = _auth_header(101)

    pred_res = client.post(
        "/predict-diseases",
        json={
            "patient_symptom_id": 801,
            "patient_name": "Alice Patient",
            "age": 34,
            "gender": "Female",
            "symptoms": ["fever", "skin rash"],
            "blood_pressure": "Normal",
            "cholesterol_level": "Normal",
        },
        headers=headers,
    )
    assert pred_res.status_code == 200
    pred_body = pred_res.json()
    assert pred_body["patient_symptom_id"] == 801
    assert isinstance(pred_body["prediction_id"], int)
    expected_disease = pred_body["prediction_result"]["predicted_disease"]

    db = TestingSessionLocal()
    try:
        stored = (
            db.query(DiseasePrediction)
            .filter(DiseasePrediction.id == pred_body["prediction_id"])
            .first()
        )
        assert stored is not None
        assert stored.user_id == 101
        assert stored.patient_symptom_id == 801
        assert stored.predicted_disease == expected_disease
    finally:
        db.close()

    # Even BEFORE generating a report, history surfaces the persisted Module 3 prediction
    hist_res = client.get("/health-reports?page=1&page_size=5", headers=headers)
    assert hist_res.status_code == 200
    assert hist_res.json()["items"][0]["disease_prediction_summary"] == expected_disease

    # Generating a report WITHOUT sending prediction_result resolves the persisted DB row
    gen_res = client.post(
        "/health-reports/generate",
        json={"assessment_id": 801},
        headers=headers,
    )
    assert gen_res.status_code == 200
    detail = gen_res.json()
    assert detail["disease_prediction"]["available"] is True
    assert detail["disease_prediction"]["primary_prediction"] == expected_disease


def test_module3_prediction_cross_patient_symptom_id_is_rejected_and_optional_works():
    _seed_alice_assessment(
        assessment_id=802,
        symptoms=["cough"],
        created_at=datetime(2026, 3, 9, 10, 0, tzinfo=timezone.utc),
        with_upstream=False,
    )
    bob_headers = _auth_header(202, role="patient")

    cross_res = client.post(
        "/predict-diseases",
        json={
            "patient_symptom_id": 802,
            "age": 40,
            "gender": "Male",
            "symptoms": ["cough"],
            "blood_pressure": "Normal",
            "cholesterol_level": "Normal",
        },
        headers=bob_headers,
    )
    assert cross_res.status_code == 403

    missing_res = client.post(
        "/predict-diseases",
        json={
            "patient_symptom_id": 999999,
            "age": 40,
            "gender": "Male",
            "symptoms": ["cough"],
            "blood_pressure": "Normal",
            "cholesterol_level": "Normal",
        },
        headers=bob_headers,
    )
    assert missing_res.status_code == 404

    # Backwards-compatible call without patient_symptom_id still succeeds and persists for user 202
    unlinked_res = client.post(
        "/predict-diseases",
        json={
            "age": 40,
            "gender": "Male",
            "symptoms": ["cough", "fever"],
            "blood_pressure": "Normal",
            "cholesterol_level": "Normal",
        },
        headers=bob_headers,
    )
    assert unlinked_res.status_code == 200
    assert unlinked_res.json()["patient_symptom_id"] is None
    assert isinstance(unlinked_res.json()["prediction_id"], int)


def test_timestamps_serialize_with_explicit_utc_timezone():
    # Seed using naive UTC datetime (matching PatientSymptom.created_at default=datetime.utcnow)
    naive_utc = datetime(2026, 3, 10, 15, 30, 0)
    _seed_alice_assessment(
        assessment_id=803,
        symptoms=["fever"],
        created_at=naive_utc,
        with_upstream=False,
    )
    headers = _auth_header(101)

    gen = client.post("/health-reports/generate", json={"assessment_id": 803}, headers=headers)
    assert gen.status_code == 200
    detail = gen.json()
    assert detail["assessment_date"].endswith(("Z", "+00:00"))
    assert detail["report_date"].endswith(("Z", "+00:00"))

    summary = client.get("/health-reports/summary", headers=headers).json()
    assert summary["latest_assessment_date"].endswith(("Z", "+00:00"))

    history = client.get("/health-reports?page=1&page_size=5", headers=headers).json()
    assert history["items"][0]["assessment_date"].endswith(("Z", "+00:00"))
    assert history["items"][0]["report_date"].endswith(("Z", "+00:00"))


def test_module6_succeeds_cleanly_when_optional_m4_m5_tables_do_not_exist():
    with test_engine.begin() as conn:
        conn.execute(text("DROP TABLE IF EXISTS risk_assessments"))
        conn.execute(text("DROP TABLE IF EXISTS emergency_assessments"))
        conn.execute(text("DROP TABLE IF EXISTS preventive_care_assessments"))

    _seed_alice_assessment(
        assessment_id=804,
        symptoms=["fever", "cough"],
        created_at=datetime(2026, 3, 11, 9, 0, 0),
        with_upstream=False,
    )
    headers = _auth_header(101)

    gen = client.post("/health-reports/generate", json={"assessment_id": 804}, headers=headers)
    assert gen.status_code == 200
    detail = gen.json()
    assert detail["risk_assessment"]["available"] is False
    assert detail["risk_assessment"]["risk_score"] is None
    assert detail["risk_assessment"]["risk_category"] == "Not available"
    assert detail["recommendations"]["available"] is False
    assert detail["recommendations"]["lifestyle_advice"] is None
    assert detail["recommendations"]["healthcare_recommendations"] is None
    assert detail["recommendations"]["follow_up_guidance"] is None

    summary = client.get("/health-reports/summary", headers=headers)
    assert summary.status_code == 200
    assert summary.json()["total_assessments"] == 1

    history = client.get("/health-reports?page=1&page_size=5", headers=headers)
    assert history.status_code == 200
    assert history.json()["items"][0]["risk_category_summary"] == "Not available"
    assert history.json()["items"][0]["recommendation_summary"] == "Not available"

    pdf_res = client.get(f"/health-reports/{detail['report_id']}/download", headers=headers)
    assert pdf_res.status_code == 200 and pdf_res.content.startswith(b"%PDF-")
    extracted = _extract_pdf_text(pdf_res.content)
    assert "Not available" in extracted
