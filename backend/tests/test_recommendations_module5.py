"""
Module 5 - Member 5: Comprehensive End-to-End & Unit Tests for Treatment Recommendations.

Covers all 12 required validation scenarios:
1. Valid assessment generates recommendations.
2. Recommendations match the predicted condition.
3. Preventive care suggestions are returned.
4. Lifestyle advice is returned (diet, physical_activity, sleep, general_wellness).
5. Follow-up guidance changes according to risk (Low vs Moderate vs High).
6. Missing assessment information is handled cleanly.
7. Uncertain prediction is communicated correctly.
8. High-risk cases prioritize professional evaluation.
9. One user cannot access another user's recommendations (user isolation).
10. Previous recommendations can be retrieved (by assessment_id and history).
11. Invalid assessment IDs return appropriate HTTP errors.
12. Deduplication and frontend-consumable structured API contract validation.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Ensure SECRET_KEY and DATABASE_URL exist before importing backend modules
os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")
os.environ.setdefault("SECRET_KEY", "test-secret-key-for-module5-pytest-suite-0123456789")

from backend.database.models import (  # noqa: E402
    Base,
    PatientSymptom,
    RecommendationKnowledgeBase,
    RiskAssessment,
    TreatmentRecommendationSession,
    User,
    UserRecommendation,
)
from backend.routes.recommendations import router as recommendations_router  # noqa: E402
from backend.services.security import (  # noqa: E402
    create_access_token,
    get_current_user,
    get_db,
    get_password_hash,
)
from module4.risk_assessment_integration.backend.risk_assessment_router import (  # noqa: E402
    router as risk_router,
)


@pytest.fixture()
def test_env(tmp_path: Path):
    """Create an isolated SQLite database and FastAPI TestClient per test."""
    db_file = tmp_path / "module5_test.db"
    engine = create_engine(
        f"sqlite:///{db_file}",
        connect_args={"check_same_thread": False},
    )
    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine,
    )
    Base.metadata.create_all(bind=engine)

    app = FastAPI()
    app.include_router(risk_router)
    app.include_router(recommendations_router)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    # Create two users (User A and User B)
    db = TestingSessionLocal()
    user_a = User(
        full_name="Alice Patient",
        email="alice@example.com",
        hashed_password=get_password_hash("StrongPass!123"),
        role="patient",
        is_active=True,
    )
    user_b = User(
        full_name="Bob Patient",
        email="bob@example.com",
        hashed_password=get_password_hash("StrongPass!456"),
        role="patient",
        is_active=True,
    )
    db.add_all([user_a, user_b])
    db.commit()
    db.refresh(user_a)
    db.refresh(user_b)

    # Override get_current_user to read our test DB session with JWT
    from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
    import jwt
    from backend.services.security import ALGORITHM, SECRET_KEY

    bearer = HTTPBearer()

    def override_current_user(
        credentials: HTTPAuthorizationCredentials = pytest.importorskip("fastapi").Depends(bearer),
        session=pytest.importorskip("fastapi").Depends(override_get_db),
    ):
        payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        uid = int(payload["sub"])
        return session.query(User).filter(User.id == uid).first()

    app.dependency_overrides[get_current_user] = override_current_user

    token_a = create_access_token({"sub": str(user_a.id), "role": "patient"})
    token_b = create_access_token({"sub": str(user_b.id), "role": "patient"})

    client = TestClient(app)

    yield {
        "client": client,
        "db": db,
        "SessionLocal": TestingSessionLocal,
        "user_a": user_a,
        "user_b": user_b,
        "headers_a": {"Authorization": f"Bearer {token_a}"},
        "headers_b": {"Authorization": f"Bearer {token_b}"},
    }

    db.close()
    engine.dispose()


def _create_symptom_record(
    db,
    user_id: int,
    symptoms: list[str],
    age: int = 34,
    gender: str = "Female",
    duration_days: int = 2,
    blood_pressure: str = "Normal",
    cholesterol_level: str = "Normal",
) -> PatientSymptom:
    record = PatientSymptom(
        user_id=user_id,
        age=age,
        gender=gender,
        symptoms=json.dumps(symptoms),
        duration_days=duration_days,
        blood_pressure=blood_pressure,
        cholesterol_level=cholesterol_level,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


# 1, 2, 3, 4. Valid assessment generates structured condition-matched recommendations
def test_valid_assessment_generates_structured_recommendations(test_env):
    db = test_env["db"]
    client = test_env["client"]
    user_a = test_env["user_a"]
    headers_a = test_env["headers_a"]

    symptom = _create_symptom_record(
        db,
        user_a.id,
        symptoms=["headache", "dizziness"],
        age=48,
        duration_days=2,
        blood_pressure="High",
        cholesterol_level="High",
    )

    # Run Module 4 risk assessment endpoint
    risk_resp = client.post(
        "/api/risk/assessment",
        json={"patient_symptom_id": symptom.id},
        headers=headers_a,
    )
    assert risk_resp.status_code == 200

    # Generate Module 5 recommendations with explicit Module 3 prediction context
    resp = client.post(
        "/recommendations/generate",
        json={
            "assessment_id": symptom.id,
            "prediction": {
                "predicted_disease": "Hypertension",
                "confidence": "Moderate",
                "confidence_score": 0.72,
            },
        },
        headers=headers_a,
    )
    assert resp.status_code == 200
    body = resp.json()

    assert body["assessment_id"] == symptom.id
    assert body["prediction"]["condition"] == "Hypertension"
    assert body["prediction"]["is_confirmed"] is False
    assert body["prediction"]["is_uncertain"] is False
    assert body["risk_assessment"]["risk_level"] in {"Low", "Moderate", "High"}

    recs = body["recommendations"]
    assert len(recs["healthcare"]) > 0
    assert any("blood pressure" in item["recommendation_text"].lower() for item in recs["healthcare"])
    assert len(recs["preventive_care"]) > 0
    assert any(item["source"] for item in recs["preventive_care"])

    lifestyle = recs["lifestyle"]
    assert len(lifestyle["diet"]) > 0
    assert len(lifestyle["physical_activity"]) > 0
    assert len(lifestyle["sleep"]) > 0
    assert len(lifestyle["general_wellness"]) > 0
    assert len(recs["follow_up"]) > 0
    assert "do not replace professional medical evaluation" in body["medical_disclaimer"].lower()

    # Check DB persistence in user_recommendations & treatment_recommendation_sessions
    session_rows = db.query(TreatmentRecommendationSession).filter_by(
        user_id=user_a.id, assessment_id=symptom.id
    ).all()
    assert len(session_rows) == 1
    user_recs = db.query(UserRecommendation).filter_by(
        user_id=user_a.id, assessment_id=symptom.id
    ).all()
    assert len(user_recs) > 0


# 5. Follow-up guidance changes according to risk (Low vs Moderate vs High)
def test_follow_up_guidance_varies_by_risk_level(test_env):
    db = test_env["db"]
    client = test_env["client"]
    user_a = test_env["user_a"]
    headers_a = test_env["headers_a"]

    symptom = _create_symptom_record(db, user_a.id, ["cough", "fatigue"], duration_days=2)

    low_resp = client.post(
        "/recommendations/generate",
        json={
            "assessment_id": symptom.id,
            "prediction": {"predicted_disease": "Asthma", "confidence": "Moderate", "confidence_score": 0.75},
            "risk_assessment": {"risk_category": "Low", "severity_level": "Mild", "emergency_detected": False},
        },
        headers=headers_a,
    )
    assert low_resp.status_code == 200
    low_body = low_resp.json()
    assert low_body["follow_up_summary"]["priority"] == "routine"

    mod_resp = client.post(
        "/recommendations/generate",
        json={
            "assessment_id": symptom.id,
            "prediction": {"predicted_disease": "Asthma", "confidence": "Moderate", "confidence_score": 0.75},
            "risk_assessment": {"risk_category": "Moderate", "severity_level": "Moderate", "emergency_detected": False},
        },
        headers=headers_a,
    )
    assert mod_resp.status_code == 200
    mod_body = mod_resp.json()
    assert mod_body["follow_up_summary"]["priority"] == "moderate"
    assert any(
        "healthcare" in item["recommendation_text"].lower()
        for item in mod_body["recommendations"]["follow_up"]
    )

    high_resp = client.post(
        "/recommendations/generate",
        json={
            "assessment_id": symptom.id,
            "prediction": {"predicted_disease": "Asthma", "confidence": "Moderate", "confidence_score": 0.75},
            "risk_assessment": {"risk_category": "High", "severity_level": "Severe", "emergency_detected": True},
        },
        headers=headers_a,
    )
    assert high_resp.status_code == 200
    high_body = high_resp.json()
    assert high_body["follow_up_summary"]["priority"] == "urgent"
    assert "immediately" in high_body["follow_up_summary"]["timeframe"].lower()


# 6. Missing assessment information is handled cleanly
def test_missing_assessment_information_handled(test_env):
    client = test_env["client"]
    headers_a = test_env["headers_a"]

    # Completely empty request
    resp_empty = client.post("/recommendations/generate", json={}, headers=headers_a)
    assert resp_empty.status_code == 422

    # Patient dict with empty symptoms and no prediction/risk
    resp_missing = client.post(
        "/recommendations/generate",
        json={"patient": {"age": 30, "symptoms": []}},
        headers=headers_a,
    )
    assert resp_missing.status_code == 422


# 7. Uncertain prediction is communicated correctly
def test_uncertain_prediction_communicated_safely(test_env):
    db = test_env["db"]
    client = test_env["client"]
    user_a = test_env["user_a"]
    headers_a = test_env["headers_a"]

    symptom = _create_symptom_record(db, user_a.id, ["fever", "fatigue"], duration_days=2)
    resp = client.post(
        "/recommendations/generate",
        json={
            "assessment_id": symptom.id,
            "prediction": {
                "predicted_disease": "Asthma",
                "confidence": "Low Experimental Model Score",
                "confidence_score": 0.25,
            },
            "risk_assessment": {"risk_category": "Low", "severity_level": "Mild", "emergency_detected": False},
        },
        headers=headers_a,
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["prediction"]["is_confirmed"] is False
    assert body["prediction"]["is_uncertain"] is True
    assert "uncertain" in body["prediction"]["uncertainty_notice"].lower()
    assert any(
        "uncertain" in item["recommendation_text"].lower() or "evaluation" in item["recommendation_text"].lower()
        for item in body["recommendations"]["healthcare"]
    )


# 8. High-risk cases prioritize professional evaluation & do not obscure warnings
def test_high_risk_prioritizes_professional_evaluation(test_env):
    db = test_env["db"]
    client = test_env["client"]
    user_a = test_env["user_a"]
    headers_a = test_env["headers_a"]

    symptom = _create_symptom_record(
        db,
        user_a.id,
        ["chest pain", "difficulty breathing"],
        age=62,
        duration_days=1,
        blood_pressure="High",
    )

    # Module 4 automatically detects emergency from chest pain / difficulty breathing
    risk_resp = client.post(
        "/api/risk/assessment",
        json={"patient_symptom_id": symptom.id},
        headers=headers_a,
    )
    assert risk_resp.status_code == 200

    resp = client.post(
        "/recommendations/generate",
        json={"assessment_id": symptom.id},
        headers=headers_a,
    )
    assert resp.status_code == 200
    body = resp.json()

    assert body["risk_assessment"]["risk_level"] == "High"
    assert body["risk_assessment"]["emergency_detected"] is True
    assert "not sufficient" in body["risk_assessment"]["high_risk_warning"].lower()
    # Routine lifestyle advice must not obscure high-risk/emergency warnings
    lifestyle = body["recommendations"]["lifestyle"]
    assert lifestyle["diet"] == []
    assert lifestyle["physical_activity"] == []
    assert lifestyle["sleep"] == []
    assert lifestyle["general_wellness"] == []
    assert any(
        "not sufficient" in item["recommendation_text"].lower()
        or "urgent" in item["recommendation_text"].lower()
        for item in body["recommendations"]["follow_up"]
    )


# 9. One user cannot access another user's recommendations (or spoof user_id)
def test_user_isolation_and_ownership_protection(test_env):
    db = test_env["db"]
    client = test_env["client"]
    user_a = test_env["user_a"]
    user_b = test_env["user_b"]
    headers_a = test_env["headers_a"]
    headers_b = test_env["headers_b"]

    symptom_a = _create_symptom_record(db, user_a.id, ["fever", "cough"])

    # User A generates recommendations (also try passing spoofed user_id in payload; must ignore)
    gen_resp = client.post(
        "/recommendations/generate",
        json={"assessment_id": symptom_a.id, "user_id": user_b.id},
        headers=headers_a,
    )
    assert gen_resp.status_code == 200

    # User B tries to generate for User A's assessment -> 403
    forbidden_gen = client.post(
        "/recommendations/generate",
        json={"assessment_id": symptom_a.id},
        headers=headers_b,
    )
    assert forbidden_gen.status_code == 403

    # User B tries to retrieve User A's assessment recommendations -> 403
    forbidden_get = client.get(
        f"/recommendations/{symptom_a.id}",
        headers=headers_b,
    )
    assert forbidden_get.status_code == 403

    # User B's history must remain empty
    hist_b = client.get("/recommendations/history", headers=headers_b)
    assert hist_b.status_code == 200
    assert hist_b.json()["total"] == 0


# 10 & 12. Previous recommendations retrieval & deduplication on regeneration
def test_retrieve_previous_recommendations_and_history_dedup(test_env):
    db = test_env["db"]
    client = test_env["client"]
    user_a = test_env["user_a"]
    headers_a = test_env["headers_a"]

    symptom = _create_symptom_record(db, user_a.id, ["fever", "sore throat", "cough"])

    # Generate twice for the same assessment
    first = client.post(
        "/recommendations/generate",
        json={"assessment_id": symptom.id},
        headers=headers_a,
    )
    assert first.status_code == 200

    second = client.post(
        "/recommendations/generate",
        json={"assessment_id": symptom.id},
        headers=headers_a,
    )
    assert second.status_code == 200

    # Ensure no duplicate session rows exist
    sessions = db.query(TreatmentRecommendationSession).filter_by(
        user_id=user_a.id, assessment_id=symptom.id
    ).all()
    assert len(sessions) == 1

    # Retrieve by assessment_id
    get_resp = client.get(f"/recommendations/{symptom.id}", headers=headers_a)
    assert get_resp.status_code == 200
    assert get_resp.json()["assessment_id"] == symptom.id

    # Retrieve history
    hist_resp = client.get("/recommendations/history", headers=headers_a)
    assert hist_resp.status_code == 200
    hist_data = hist_resp.json()
    assert hist_data["total"] == 1
    assert hist_data["history"][0]["assessment_id"] == symptom.id
    assert hist_data["history"][0]["recommendation_count"] > 0


# 11. Invalid assessment IDs return appropriate HTTP errors
def test_invalid_assessment_ids_return_errors(test_env):
    client = test_env["client"]
    headers_a = test_env["headers_a"]

    # Non-existent assessment ID
    resp_404 = client.get("/recommendations/999999", headers=headers_a)
    assert resp_404.status_code == 404

    gen_404 = client.post(
        "/recommendations/generate",
        json={"assessment_id": 999999},
        headers=headers_a,
    )
    assert gen_404.status_code == 404

    # Invalid negative / non-numeric IDs
    resp_neg = client.get("/recommendations/0", headers=headers_a)
    assert resp_neg.status_code == 422

    resp_str = client.get("/recommendations/not-an-id", headers=headers_a)
    assert resp_str.status_code == 422


# Verify active knowledge base seeding respects is_active=False
def test_knowledge_base_respects_inactive_entries(test_env):
    db = test_env["db"]
    client = test_env["client"]
    user_a = test_env["user_a"]
    headers_a = test_env["headers_a"]

    symptom = _create_symptom_record(db, user_a.id, ["headache", "dizziness"], blood_pressure="High")
    # Trigger KB seeding once
    resp1 = client.post(
        "/recommendations/generate",
        json={
            "assessment_id": symptom.id,
            "prediction": {"predicted_disease": "Hypertension", "confidence": "Moderate", "confidence_score": 0.8},
            "risk_assessment": {"risk_category": "Low", "severity_level": "Mild"},
        },
        headers=headers_a,
    )
    assert resp1.status_code == 200

    # Deactivate a Hypertension healthcare KB row
    row = (
        db.query(RecommendationKnowledgeBase)
        .filter_by(condition_name="Hypertension", recommendation_type="healthcare")
        .first()
    )
    assert row is not None
    row.is_active = False
    db.commit()

    resp2 = client.post(
        "/recommendations/generate",
        json={
            "assessment_id": symptom.id,
            "prediction": {"predicted_disease": "Hypertension", "confidence": "Moderate", "confidence_score": 0.8},
            "risk_assessment": {"risk_category": "Low", "severity_level": "Mild"},
        },
        headers=headers_a,
    )
    assert resp2.status_code == 200
    returned_ids = {item.get("recommendation_id") for item in resp2.json()["recommendations"]["healthcare"]}
    assert row.recommendation_id not in returned_ids
