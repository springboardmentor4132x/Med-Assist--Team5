"""
Unit and integration tests for Module 5 – Component 2: Preventive Care Suggestions.

Covers all 12 required test scenarios:
1. Valid assessment generates preventive suggestions.
2. Suggestions are relevant to the identified health concern.
3. Different health concerns retrieve appropriate, distinct suggestions.
4. Suggestions are retrieved from the RecommendationKnowledgeBase table.
5. Inactive suggestions (is_active=False) are never returned.
6. Missing assessment information is handled safely.
7. Invalid assessment IDs are handled properly.
8. Uncertain predictions are handled safely without unsupported claims.
9. Duplicate suggestions are avoided.
10. User isolation and authorization are maintained.
11. Emergency indicators do not result in unsafe preventive-only guidance.
12. API response structure and medical disclaimer are valid.
"""

import os
import json
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")
os.environ.setdefault(
    "SECRET_KEY",
    "medassist_module5_preventive_care_test_secret_key_1234567890",
)

from backend.database.models import (
    Base,
    EmergencyAssessment,
    PatientSymptom,
    RecommendationKnowledgeBase,
    User,
)
from backend.main import app
from backend.services.security import create_access_token, get_db
from module5.preventive_care_suggestions.backend.services.preventive_care_service import (
    ensure_knowledge_base_seeded,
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
    """Creates clean in-memory tables and two isolated test patients."""
    Base.metadata.create_all(bind=test_engine)

    db = TestingSessionLocal()
    u1 = User(
        id=101,
        full_name="Alice Patient",
        email="alice@medassist.org",
        hashed_password="fakehash123",
        role="patient",
        is_active=True,
    )
    u2 = User(
        id=202,
        full_name="Bob Patient",
        email="bob@medassist.org",
        hashed_password="fakehash456",
        role="patient",
        is_active=True,
    )
    db.add_all([u1, u2])
    db.flush()

    # Pre-create one PatientSymptom record for Alice (id=1) and one for Bob (id=2)
    a1 = PatientSymptom(
        id=1,
        user_id=101,
        age=42,
        gender="Female",
        symptoms=json.dumps(["fever", "cough"]),
        duration_days=3,
        blood_pressure="High",
        cholesterol_level="Normal",
    )
    a2 = PatientSymptom(
        id=2,
        user_id=202,
        age=55,
        gender="Male",
        symptoms=json.dumps(["fatigue"]),
        duration_days=5,
        blood_pressure="Normal",
        cholesterol_level="High",
    )
    db.add_all([a1, a2])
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
def alice_token():
    return create_access_token(data={"sub": "101", "role": "patient"})


@pytest.fixture
def bob_token():
    return create_access_token(data={"sub": "202", "role": "patient"})


# -------------------------------------------------------------
# Required Test Cases (1 - 12)
# -------------------------------------------------------------


def test_1_valid_assessment_generates_preventive_suggestions(alice_token):
    """Test 1: Valid assessment_id generates preventive care suggestions."""
    res = client.post(
        "/api/preventive-care/generate",
        json={"assessment_id": 1},
        headers={"Authorization": f"Bearer {alice_token}"},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["assessment_id"] == 1
    assert data["record_id"] is not None
    assert data["status"] == "generated"
    assert len(data["suggestions"]) >= 2
    assert "Hypertension" in data["identified_concerns"]
    assert "Respiratory Infection Prevention" in data["identified_concerns"]


def test_2_suggestions_are_relevant_to_identified_concern(alice_token):
    """Test 2: Suggestions match the identified health concern and explain why."""
    res = client.post(
        "/api/preventive-care/generate",
        json={
            "predicted_disease": "Diabetes Mellitus",
            "symptoms": ["fatigue"],
            "blood_pressure": "Normal",
            "cholesterol_level": "Normal",
        },
        headers={"Authorization": f"Bearer {alice_token}"},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["identified_concerns"] == ["Diabetes Mellitus"]
    assert len(data["suggestions"]) >= 1
    for item in data["suggestions"]:
        assert item["condition_name"] == "Diabetes Mellitus"
        assert item["recommendation_type"] == "preventive_care"
        assert item["relevance_reason"]
        assert item["source"]


def test_3_different_health_concerns_retrieve_distinct_suggestions(alice_token):
    """Test 3: Distinct health concerns yield distinct preventive suggestions (not identical generic output)."""
    res_asthma = client.post(
        "/api/preventive-care/generate",
        json={"predicted_disease": "Asthma", "symptoms": ["cough"]},
        headers={"Authorization": f"Bearer {alice_token}"},
    )
    res_dengue = client.post(
        "/api/preventive-care/generate",
        json={"predicted_disease": "Dengue Fever", "symptoms": ["fever"]},
        headers={"Authorization": f"Bearer {alice_token}"},
    )
    assert res_asthma.status_code == 200
    assert res_dengue.status_code == 200

    asthma_texts = {s["recommendation_text"] for s in res_asthma.json()["suggestions"]}
    dengue_texts = {s["recommendation_text"] for s in res_dengue.json()["suggestions"]}
    assert asthma_texts != dengue_texts
    assert any("triggers" in t.lower() or "allergen" in t.lower() or "smoke" in t.lower() for t in asthma_texts)
    assert any("mosquito" in t.lower() or "insect" in t.lower() for t in dengue_texts)


def test_4_suggestions_retrieved_from_knowledge_base(alice_token):
    """Test 4: Suggestions are retrieved dynamically from RecommendationKnowledgeBase."""
    db = TestingSessionLocal()
    ensure_knowledge_base_seeded(db)
    custom_rule = RecommendationKnowledgeBase(
        condition_name="Migraine",
        recommendation_type="preventive_care",
        recommendation_text="KB custom preventive rule: maintain dark quiet rest space during prodrome.",
        relevance_reason="Verified test rule from RecommendationKnowledgeBase.",
        source="NINDS (NIH) - Migraine Information",
        is_active=True,
    )
    db.add(custom_rule)
    db.commit()
    db.refresh(custom_rule)
    custom_id = custom_rule.recommendation_id
    db.close()

    res = client.post(
        "/api/preventive-care/generate",
        json={"predicted_disease": "Migraine"},
        headers={"Authorization": f"Bearer {alice_token}"},
    )
    assert res.status_code == 200
    returned_ids = {s["recommendation_id"] for s in res.json()["suggestions"]}
    assert custom_id in returned_ids


def test_5_inactive_suggestions_are_not_returned(alice_token):
    """Test 5: Knowledge base entries with is_active=False are strictly excluded."""
    db = TestingSessionLocal()
    ensure_knowledge_base_seeded(db)
    # Deactivate all Hypertension rules and verify none are returned
    db.query(RecommendationKnowledgeBase).filter(
        RecommendationKnowledgeBase.condition_name == "Hypertension"
    ).update({"is_active": False})
    db.commit()
    db.close()

    kb_res = client.get("/api/preventive-care/knowledge-base?condition_name=Hypertension")
    assert kb_res.status_code == 200
    assert kb_res.json()["total_active_rules"] == 0

    gen_res = client.post(
        "/api/preventive-care/generate",
        json={"predicted_disease": "Hypertension", "blood_pressure": "High"},
        headers={"Authorization": f"Bearer {alice_token}"},
    )
    assert gen_res.status_code == 200
    assert gen_res.json()["suggestions"] == []


def test_6_missing_assessment_information_handled_safely(alice_token):
    """Test 6: Empty/missing assessment payload returns insufficient_information safely."""
    res = client.post(
        "/api/preventive-care/generate",
        json={},
        headers={"Authorization": f"Bearer {alice_token}"},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "insufficient_information"
    assert data["suggestions"] == []
    assert "insufficient" in data["message"].lower()


def test_7_invalid_assessment_ids_handled_properly(alice_token):
    """Test 7: Invalid assessment IDs return 422 (non-positive/non-int) or 404 (not found)."""
    res_bad_type = client.post(
        "/api/preventive-care/generate",
        json={"assessment_id": -5},
        headers={"Authorization": f"Bearer {alice_token}"},
    )
    assert res_bad_type.status_code == 422

    res_missing = client.post(
        "/api/preventive-care/generate",
        json={"assessment_id": 99999},
        headers={"Authorization": f"Bearer {alice_token}"},
    )
    assert res_missing.status_code == 404

    get_missing = client.get(
        "/api/preventive-care/99999",
        headers={"Authorization": f"Bearer {alice_token}"},
    )
    assert get_missing.status_code == 404


def test_8_uncertain_and_unmapped_predictions_handled_safely(alice_token):
    """Test 8: Experimental/uncertain or unmapped diseases avoid unsupported claims."""
    # Case A: Experimental Model Score with competing top_predictions
    res_uncertain = client.post(
        "/api/preventive-care/generate",
        json={
            "predicted_disease": "Influenza",
            "confidence_tier": "Experimental Model Score",
            "top_predictions": [
                {"disease": "Influenza"},
                {"disease": "Common Cold"},
            ],
            "symptoms": ["cough"],
        },
        headers={"Authorization": f"Bearer {alice_token}"},
    )
    assert res_uncertain.status_code == 200
    d1 = res_uncertain.json()
    assert d1["prediction_uncertain"] is True
    assert d1["uncertainty_notice"] is not None
    assert "confirmed diagnosis" in d1["uncertainty_notice"].lower()
    assert "experimental" in d1["uncertainty_notice"].lower()

    # Case B: Unmapped condition (e.g. Appendicitis) does not fabricate disease-specific rules
    res_unmapped = client.post(
        "/api/preventive-care/generate",
        json={"predicted_disease": "Appendicitis"},
        headers={"Authorization": f"Bearer {alice_token}"},
    )
    assert res_unmapped.status_code == 200
    d2 = res_unmapped.json()
    assert d2["status"] == "unmapped_condition"
    assert d2["unmapped_conditions"] == ["Appendicitis"]
    assert d2["suggestions"] == []


def test_9_duplicate_suggestions_are_avoided(alice_token):
    """Test 9: Overlapping signals (disease + vitals + symptoms) produce zero duplicates."""
    res = client.post(
        "/api/preventive-care/generate",
        json={
            "predicted_disease": "Influenza",
            "symptoms": ["fever", "cough", "sore throat", "runny nose"],
            "blood_pressure": "High",
            "top_predictions": [
                {"disease": "Influenza"},
                {"disease": "Common Cold"},
            ],
        },
        headers={"Authorization": f"Bearer {alice_token}"},
    )
    assert res.status_code == 200
    suggestions = res.json()["suggestions"]
    ids = [s["recommendation_id"] for s in suggestions]
    texts = [s["recommendation_text"].strip().lower() for s in suggestions]
    assert len(ids) == len(set(ids))
    assert len(texts) == len(set(texts))


def test_10_user_isolation_and_authorization(alice_token, bob_token):
    """Test 10: Unauthenticated requests fail and users cannot access another user's assessment."""
    # Unauthenticated request rejected
    unauth = client.post("/api/preventive-care/generate", json={"assessment_id": 1})
    assert unauth.status_code in (401, 403)

    # Alice generates for her assessment #1
    alice_gen = client.post(
        "/api/preventive-care/generate",
        json={"assessment_id": 1},
        headers={"Authorization": f"Bearer {alice_token}"},
    )
    assert alice_gen.status_code == 200

    # Bob cannot generate for Alice's assessment #1
    bob_gen = client.post(
        "/api/preventive-care/generate",
        json={"assessment_id": 1},
        headers={"Authorization": f"Bearer {bob_token}"},
    )
    assert bob_gen.status_code == 403

    # Bob cannot retrieve Alice's assessment #1 preventive care record
    bob_get = client.get(
        "/api/preventive-care/1",
        headers={"Authorization": f"Bearer {bob_token}"},
    )
    assert bob_get.status_code == 403

    # Alice retrieves her own assessment #1 record successfully
    alice_get = client.get(
        "/api/preventive-care/1",
        headers={"Authorization": f"Bearer {alice_token}"},
    )
    assert alice_get.status_code == 200
    assert alice_get.json()["assessment_id"] == 1


def test_11_emergency_indicators_prioritize_urgent_care(alice_token):
    """Test 11: Emergency flags/DB records suppress preventive-only guidance and prioritize urgent care."""
    # Case A: Explicit emergency symptom detected via Module 4 rule integration
    res_sym = client.post(
        "/api/preventive-care/generate",
        json={
            "symptoms": ["severe chest pain", "cough"],
            "predicted_disease": "Hypertension",
        },
        headers={"Authorization": f"Bearer {alice_token}"},
    )
    assert res_sym.status_code == 200
    d1 = res_sym.json()
    assert d1["emergency_priority"] is True
    assert d1["status"] == "emergency_priority"
    assert d1["suggestions"] == []
    assert "immediate medical attention" in d1["emergency_warning"].lower()
    assert "severe chest pain" in d1["matched_emergency_symptoms"]

    # Case B: Linked EmergencyAssessment record in DB for assessment_id=1
    db = TestingSessionLocal()
    db.add(
        EmergencyAssessment(
            user_id=101,
            patient_symptom_id=1,
            submitted_symptoms=json.dumps(["difficulty breathing"]),
            emergency_detected=True,
            emergency_level="URGENT",
            matched_symptoms=json.dumps(["difficulty breathing"]),
            message="Potential emergency symptoms detected.",
        )
      )  # Case C: Emergency priority must preserve prediction uncertainty
    res_uncertain_emergency = client.post(
        "/api/preventive-care/generate",
        json={
            "symptoms": ["severe chest pain", "cough"],
            "predicted_disease": "Influenza",
            "confidence_tier": "Experimental Model Score",
            "top_predictions": [
                {"disease": "Influenza"},
                {"disease": "Pneumonia"},
                {"disease": "Asthma"},
            ],
        },
        headers={"Authorization": f"Bearer {alice_token}"},
    )

    assert res_uncertain_emergency.status_code == 200

    d3 = res_uncertain_emergency.json()

    assert d3["emergency_priority"] is True
    assert d3["status"] == "emergency_priority"
    assert d3["prediction_uncertain"] is True
    assert d3["uncertainty_notice"] is not None
    assert d3["suggestions"] == []
    assert d3["emergency_warning"] is not None

    db.commit()
    db.close()

    res_db = client.post(
        "/api/preventive-care/generate",
        json={"assessment_id": 1},
        headers={"Authorization": f"Bearer {alice_token}"},
    )
    assert res_db.status_code == 200
    d2 = res_db.json()
    assert d2["emergency_priority"] is True
    assert d2["suggestions"] == []


def test_12_api_response_structure_and_safety_disclaimer(alice_token):
    """Test 12: Response includes all expected fields, verified sources, and medical disclaimer."""
    res = client.post(
        "/api/preventive-care/generate",
        json={"assessment_id": 1, "predicted_disease": "Hypertension"},
        headers={"Authorization": f"Bearer {alice_token}"},
    )
    assert res.status_code == 200
    data = res.json()
    required_keys = {
        "record_id",
        "assessment_id",
        "status",
        "identified_concerns",
        "unmapped_conditions",
        "prediction_uncertain",
        "uncertainty_notice",
        "emergency_priority",
        "emergency_warning",
        "matched_emergency_symptoms",
        "suggestions",
        "message",
        "medical_disclaimer",
        "generated_at",
    }
    assert required_keys.issubset(data.keys())
    assert "not a medical diagnosis" in data["medical_disclaimer"].lower()
    assert "do not prescribe" in data["medical_disclaimer"].lower()
    for s in data["suggestions"]:
        assert {"recommendation_id", "condition_name", "recommendation_type", "recommendation_text", "relevance_reason", "source"} == set(s.keys())
        assert s["recommendation_type"] == "preventive_care"

def test_fever_and_chills_do_not_trigger_respiratory_prevention(alice_token):
    """Fever and chills alone must not imply a respiratory condition."""
    res = client.post(
        "/api/preventive-care/generate",
        json={
            "predicted_disease": "Chickenpox",
            "symptoms": ["fever", "chills"],
        },
        headers={"Authorization": f"Bearer {alice_token}"},
    )

    assert res.status_code == 200
    data = res.json()
    assert data["unmapped_conditions"] == ["Chickenpox"]
    assert "Respiratory Infection Prevention" not in data["identified_concerns"]
    assert data["suggestions"] == []


def test_influenza_with_cough_generates_respiratory_prevention(alice_token):
    """Influenza with cough should generate respiratory prevention suggestions."""
    res = client.post(
        "/api/preventive-care/generate",
        json={
            "predicted_disease": "Influenza",
            "symptoms": ["cough", "fever"],
        },
        headers={"Authorization": f"Bearer {alice_token}"},
    )

    assert res.status_code == 200
    data = res.json()
    assert "Respiratory Infection Prevention" in data["identified_concerns"]
    assert len(data["suggestions"]) >= 1
    assert all(
        item["condition_name"] == "Respiratory Infection Prevention"
        for item in data["suggestions"]
    )
