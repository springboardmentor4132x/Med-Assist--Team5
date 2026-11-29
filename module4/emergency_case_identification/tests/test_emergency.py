"""
Unit and integration tests for Module 4: Emergency Case Identification.
Covers all 8 required test scenarios, clinical rule coverage, validation,
database persistence, authentication/user isolation, and documented rules API.
"""

import os
from datetime import datetime, timedelta, timezone
import json
import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

# Provide deterministic test defaults when running without a local .env file
os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")
os.environ.setdefault(
    "SECRET_KEY",
    "medassist_module4_test_secret_key_for_unit_tests_only_1234567890",
)

from backend.database.models import Base, EmergencyAssessment, RevokedToken, User
from backend.main import app
from backend.services.security import (
    ALGORITHM,
    SECRET_KEY,
    create_access_token,
    get_db,
    hash_token,
)
from module4.emergency_case_identification.backend.services.emergency_identifier import (
    identify_emergency_cases,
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


@pytest.fixture(autouse=True)
def setup_test_db():
    """Creates fresh tables before each test and cleans up afterward."""
    Base.metadata.create_all(bind=test_engine)

    db = TestingSessionLocal()
    db.add(
        User(
            id=101,
            full_name="Jane Patient",
            email="jane@medassist.org",
            hashed_password="fakehash123",
            role="patient",
        )
    )
    db.add(
        User(
            id=202,
            full_name="Bob Patient",
            email="bob@medassist.org",
            hashed_password="fakehash456",
            role="patient",
        )
    )
    db.commit()
    db.close()

    def override_get_db():
        session = TestingSessionLocal()
        try:
            yield session
        finally:
            session.close()

    prev_overrides = app.dependency_overrides.copy()
    app.dependency_overrides[get_db] = override_get_db

    yield

    app.dependency_overrides.clear()
    app.dependency_overrides.update(prev_overrides)
    Base.metadata.drop_all(bind=test_engine)


client = TestClient(app)


@pytest.fixture
def patient1_token():
    return create_access_token(data={"sub": "101", "role": "patient"})


@pytest.fixture
def patient2_token():
    return create_access_token(data={"sub": "202", "role": "patient"})


# -------------------------------------------------------------
# Required Test Cases (1 - 8)
# -------------------------------------------------------------


def test_case_1_severe_chest_pain():
    """Test Case 1: Severe chest pain triggers urgent emergency warning."""
    response = client.post(
        "/api/emergency/identify",
        json={"symptoms": ["Severe chest pain"]},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["emergency_detected"] is True
    assert data["emergency_level"] == "URGENT"
    assert "severe chest pain" in data["matched_symptoms"]
    assert "immediate medical attention" in data["message"].lower()
    assert data["assessment_id"] is not None


def test_case_2_severe_difficulty_breathing():
    """Test Case 2: Severe difficulty breathing triggers urgent emergency warning."""
    response = client.post(
        "/api/emergency/identify",
        json={"symptoms": ["Severe difficulty breathing"]},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["emergency_detected"] is True
    assert data["emergency_level"] == "URGENT"
    assert "severe difficulty breathing" in data["matched_symptoms"]


def test_case_3_loss_of_consciousness():
    """Test Case 3: Loss of consciousness triggers urgent emergency warning."""
    response = client.post(
        "/api/emergency/identify",
        json={"symptoms": ["Loss of consciousness"]},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["emergency_detected"] is True
    assert data["emergency_level"] == "URGENT"
    assert "loss of consciousness" in data["matched_symptoms"]


def test_case_4_sudden_facial_drooping():
    """Test Case 4: Sudden facial drooping triggers urgent emergency warning."""
    response = client.post(
        "/api/emergency/identify",
        json={"symptoms": ["Sudden facial drooping"]},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["emergency_detected"] is True
    assert data["emergency_level"] == "URGENT"
    assert "sudden facial drooping" in data["matched_symptoms"]


def test_case_5_sudden_difficulty_speaking():
    """Test Case 5: Sudden difficulty speaking triggers urgent emergency warning."""
    response = client.post(
        "/api/emergency/identify",
        json={"symptoms": ["Sudden difficulty speaking"]},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["emergency_detected"] is True
    assert data["emergency_level"] == "URGENT"
    assert "sudden difficulty speaking" in data["matched_symptoms"]


def test_case_6_mild_headache_only():
    """Test Case 6: Mild headache only returns no emergency warning without false guarantee."""
    response = client.post(
        "/api/emergency/identify",
        json={"symptoms": ["Mild headache only"]},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["emergency_detected"] is False
    assert data["emergency_level"] == "NONE"
    assert data["matched_symptoms"] == []
    assert "does not rule out a medical emergency" in data["message"].lower()


@pytest.mark.parametrize(
    "payload",
    [
        {"symptoms": []},
        {"symptoms": ["   ", ""]},
        {},
    ],
)
def test_case_7_empty_symptoms(payload):
    """Test Case 7: Empty or missing symptoms return clear 422 validation message."""
    response = client.post("/api/emergency/identify", json=payload)
    assert response.status_code == 422
    data = response.json()
    assert "detail" in data


@pytest.mark.parametrize(
    "payload",
    [
        {"symptoms": "severe chest pain"},
        {"symptoms": 12345},
        {"symptoms": None},
        {"symptoms": [123, None]},
        {"symptoms": ["12345"]},
        {"symptoms": ["!!!@@@"]},
    ],
)
def test_case_8_invalid_symptom_input(payload):
    """Test Case 8: Invalid symptom types/values are handled safely with 422."""
    response = client.post("/api/emergency/identify", json=payload)
    assert response.status_code == 422
    data = response.json()
    assert "detail" in data


# -------------------------------------------------------------
# Additional Clinical Rule, Safety, Auth & Persistence Tests
# -------------------------------------------------------------


def test_multiple_emergency_and_non_emergency_symptoms():
    """Multiple symptoms filter out non-emergency items and match emergency ones."""
    response = client.post(
        "/api/emergency/identify",
        json={
            "symptoms": [
                "severe chest pain",
                "difficulty breathing",
                "fever",
                "cough",
            ]
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["emergency_detected"] is True
    assert data["emergency_level"] == "URGENT"
    assert data["matched_symptoms"] == ["severe chest pain", "difficulty breathing"]
    assert data["submitted_symptoms"] == [
        "severe chest pain",
        "difficulty breathing",
        "fever",
        "cough",
    ]


def test_severe_uncontrolled_bleeding_and_additional_rules():
    """Core bleeding rule and medically reviewed indicators match reliably."""
    for symptom in [
        "Severe uncontrolled bleeding",
        "seizures",
        "anaphylaxis",
        "coughing up blood",
        "sudden severe headache",
    ]:
        res = identify_emergency_cases([symptom])
        assert res["emergency_detected"] is True
        assert res["emergency_level"] == "URGENT"
        assert len(res["matched_symptoms"]) == 1


def test_negation_guard_does_not_false_trigger():
    """Explicitly negated symptoms do not trigger an emergency alert."""
    res = identify_emergency_cases(["no chest pain", "denies difficulty breathing"])
    assert res["emergency_detected"] is False
    assert res["matched_symptoms"] == []


def test_database_persistence_and_user_isolation(patient1_token, patient2_token):
    """Authenticated requests persist records tied strictly to user_id."""
    res1 = client.post(
        "/api/emergency/identify",
        json={"symptoms": ["severe chest pain"]},
        headers={"Authorization": f"Bearer {patient1_token}"},
    )
    assert res1.status_code == 200
    assessment_id = res1.json()["assessment_id"]
    assert assessment_id is not None

    db = TestingSessionLocal()
    record = (
        db.query(EmergencyAssessment)
        .filter(EmergencyAssessment.id == assessment_id)
        .first()
    )
    assert record is not None
    assert record.user_id == 101
    assert record.emergency_detected is True
    assert json.loads(record.submitted_symptoms) == ["severe chest pain"]
    assert json.loads(record.matched_symptoms) == ["severe chest pain"]
    assert record.created_at is not None
    db.close()

    hist1 = client.get(
        "/api/emergency/history",
        headers={"Authorization": f"Bearer {patient1_token}"},
    )
    assert hist1.status_code == 200
    assert len(hist1.json()) == 1
    assert hist1.json()[0]["assessment_id"] == assessment_id

    hist2 = client.get(
        "/api/emergency/history",
        headers={"Authorization": f"Bearer {patient2_token}"},
    )
    assert hist2.status_code == 200
    assert hist2.json() == []


def test_revoked_or_expired_token_rejected():
    """An explicitly supplied invalid/revoked Bearer token returns 401."""
    expired = jwt.encode(
        {
            "sub": "101",
            "role": "patient",
            "exp": datetime.now(timezone.utc) - timedelta(minutes=5),
        },
        SECRET_KEY,
        algorithm=ALGORITHM,
    )
    res = client.post(
        "/api/emergency/identify",
        json={"symptoms": ["fever"]},
        headers={"Authorization": f"Bearer {expired}"},
    )
    assert res.status_code == 401

    valid_token = create_access_token(data={"sub": "101", "role": "patient"})
    db = TestingSessionLocal()
    db.add(RevokedToken(token_hash=hash_token(valid_token)))
    db.commit()
    db.close()

    res_revoked = client.post(
        "/api/emergency/identify",
        json={"symptoms": ["fever"]},
        headers={"Authorization": f"Bearer {valid_token}"},
    )
    assert res_revoked.status_code == 401


def test_documented_rules_endpoint():
    """GET /api/emergency/rules returns documented clinical rules."""
    response = client.get("/api/emergency/rules")
    assert response.status_code == 200
    data = response.json()
    assert data["total_rules"] >= 6
    rule_names = {r["warning_symptom"].lower() for r in data["rules"]}
    assert "severe chest pain" in rule_names
    assert "severe difficulty breathing" in rule_names
    assert "loss of consciousness" in rule_names
    assert "sudden facial drooping" in rule_names
    assert "sudden difficulty speaking" in rule_names
    assert "severe uncontrolled bleeding" in rule_names
