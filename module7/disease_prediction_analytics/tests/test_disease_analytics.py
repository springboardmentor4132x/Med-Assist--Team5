"""
Unit and API integration tests for Module 7 — Member 2: Disease Prediction Analytics.

Verifies:
1. Accurate disease-wise prediction counts & percentages (plus category counts).
2. Confidence-score ranges from stored numerical probabilities (`0-100%`) when available.
3. Optional missing/null confidence score & category handling without score fabrication.
4. Inclusive UTC `start_date` and `end_date` filtering.
5. Invalid date formats and `start_date > end_date` rejected cleanly (`422`).
6. Empty database handling (and missing `disease_predictions` table handling) without errors.
7. Existing authentication/RBAC rules: unauthenticated (`401`), patient (`403`),
   inactive account (`403`), and admin/doctor/clinic (`200`).
8. Zero patient PII exposure (no `user_id`, emails, names, or notes in response payload).
9. Both `GET /analytics/disease-distribution` and `GET /analytics/summary` response schemas.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import json
import os
from typing import Optional

os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")
os.environ.setdefault(
    "SECRET_KEY",
    "medassist_module7_analytics_test_secret_key_1234567890",
)

import pytest
from fastapi import FastAPI, Header, HTTPException, status
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from module7.disease_prediction_analytics.backend.routes import disease_analytics


@dataclass
class _FakeUser:
    id: int
    role: str
    is_active: bool = True


SQLITE_URL = "sqlite:///:memory:"
test_engine = create_engine(
    SQLITE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)

analytics_test_app = FastAPI(title="MedAssist AI - Module 7 Analytics Test App")
analytics_test_app.include_router(disease_analytics.router)


def _override_get_db():
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


def _override_get_current_user(authorization: Optional[str] = Header(default=None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
        )
    token = authorization.removeprefix("Bearer ").strip()
    role_map = {
        "admin-token": _FakeUser(id=1, role="admin", is_active=True),
        "doctor-token": _FakeUser(id=2, role="doctor", is_active=True),
        "clinic-token": _FakeUser(id=3, role="clinic", is_active=True),
        "patient-token": _FakeUser(id=4, role="patient", is_active=True),
        "inactive-admin-token": _FakeUser(id=5, role="admin", is_active=False),
    }
    user = role_map.get(token)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token.",
        )
    return user


def _create_prediction_table():
    with test_engine.begin() as conn:
        conn.execute(text("DROP TABLE IF EXISTS disease_predictions"))
        conn.execute(
            text(
                """
                CREATE TABLE disease_predictions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    patient_symptom_id INTEGER,
                    predicted_disease VARCHAR(150) NOT NULL,
                    confidence_tier VARCHAR(80),
                    category VARCHAR(120),
                    top_predictions_json TEXT NOT NULL,
                    notice TEXT,
                    prediction_payload_json TEXT NOT NULL,
                    created_at DATETIME NOT NULL
                )
                """
            )
        )


def _seed_row(
    *,
    user_id: int = 101,
    disease: str,
    category: Optional[str],
    prob_fraction: Optional[float],
    created_at: datetime,
    malformed_json: bool = False,
):
    if malformed_json:
        top_json = "{broken-json"
        payload_json = "{broken-json"
    else:
        entry = {"disease": disease}
        if prob_fraction is not None:
            entry["raw_model_probability"] = prob_fraction
            entry["probability_percent"] = f"{prob_fraction * 100:.1f}%"
        top_json = json.dumps([entry])
        payload_json = json.dumps(
            {
                "predicted_disease": disease,
                "confidence": "Experimental Model Score",
                "category": category,
                "primary_prediction": entry,
                "top_predictions": [entry],
                "patient_name": f"Secret Patient {user_id}",
            }
        )

    with test_engine.begin() as conn:
        conn.execute(
            text(
                """
                INSERT INTO disease_predictions (
                    user_id, patient_symptom_id, predicted_disease, confidence_tier,
                    category, top_predictions_json, notice, prediction_payload_json, created_at
                ) VALUES (
                    :user_id, NULL, :disease, 'Experimental Model Score',
                    :category, :top_json, 'Educational notice', :payload_json, :created_at
                )
                """
            ),
            {
                "user_id": user_id,
                "disease": disease,
                "category": category,
                "top_json": top_json,
                "payload_json": payload_json,
                "created_at": created_at,
            },
        )


@pytest.fixture(autouse=True)
def setup_db():
    _create_prediction_table()
    analytics_test_app.dependency_overrides[disease_analytics.get_db] = _override_get_db
    analytics_test_app.dependency_overrides[disease_analytics.get_current_user] = _override_get_current_user
    yield
    analytics_test_app.dependency_overrides.clear()


client = TestClient(analytics_test_app)
ADMIN_HEADERS = {"Authorization": "Bearer admin-token"}


def test_disease_counts_percentages_categories_and_confidence_bands():
    _seed_row(
        user_id=11,
        disease="Influenza",
        category="Respiratory",
        prob_fraction=0.82,
        created_at=datetime(2026, 12, 1, 10, 0, 0),
    )
    _seed_row(
        user_id=12,
        disease="Influenza",
        category="Respiratory",
        prob_fraction=0.64,
        created_at=datetime(2026, 12, 2, 12, 0, 0),
    )
    _seed_row(
        user_id=13,
        disease="Migraine",
        category="Neurological",
        prob_fraction=0.41,
        created_at=datetime(2026, 12, 3, 14, 0, 0),
    )
    _seed_row(
        user_id=14,
        disease="Common Cold",
        category="Respiratory",
        prob_fraction=0.18,
        created_at=datetime(2026, 12, 4, 16, 0, 0),
    )

    res = client.get("/analytics/disease-distribution", headers=ADMIN_HEADERS)
    assert res.status_code == 200
    body = res.json()

    assert body["component"] == "disease_prediction_analytics"
    assert body["total_predictions"] == 4
    assert body["distinct_diseases"] == 3
    assert body["distinct_categories"] == 2
    assert body["confidence_scores_available"] is True
    assert body["confidence_scores_available_count"] == 4

    diseases = {item["disease_name"]: item for item in body["disease_distribution"]}
    assert diseases["Influenza"]["count"] == 2
    assert diseases["Influenza"]["percentage"] == 50.0
    assert diseases["Migraine"]["count"] == 1
    assert diseases["Migraine"]["percentage"] == 25.0
    assert diseases["Common Cold"]["count"] == 1
    assert diseases["Common Cold"]["percentage"] == 25.0

    categories = {item["category_name"]: item for item in body["category_distribution"]}
    assert categories["Respiratory"]["count"] == 3
    assert categories["Respiratory"]["percentage"] == 75.0
    assert categories["Neurological"]["count"] == 1

    bands = {item["range_label"]: item for item in body["confidence_distribution"]}
    assert bands["0-24.9%"]["count"] == 1
    assert bands["25-49.9%"]["count"] == 1
    assert bands["50-74.9%"]["count"] == 1
    assert bands["75-100%"]["count"] == 1

    # Verify zero patient PII exposure
    serialized = json.dumps(body)
    assert "Secret Patient" not in serialized
    assert "user_id" not in serialized

    # Verify summary endpoint
    sum_res = client.get("/analytics/summary", headers=ADMIN_HEADERS)
    assert sum_res.status_code == 200
    sum_body = sum_res.json()
    assert sum_body["total_predictions"] == 4
    assert sum_body["top_predicted_disease"] == "Influenza"
    assert sum_body["top_predicted_disease_count"] == 2
    assert sum_body["top_predicted_disease_percentage"] == 50.0
    assert sum_body["top_category"] == "Respiratory"
    assert sum_body["average_model_score_percent"] == 51.25
    assert sum_body["latest_prediction_at"].endswith(("Z", "+00:00"))


def test_inclusive_utc_date_filtering_and_invalid_ranges():
    _seed_row(
        disease="Dengue",
        category="Infectious",
        prob_fraction=0.70,
        created_at=datetime(2026, 11, 30, 23, 59, 59),
    )
    _seed_row(
        disease="Malaria",
        category="Infectious",
        prob_fraction=0.60,
        created_at=datetime(2026, 12, 1, 0, 0, 0),
    )
    _seed_row(
        disease="Malaria",
        category="Infectious",
        prob_fraction=0.80,
        created_at=datetime(2026, 12, 5, 23, 59, 59),
    )
    _seed_row(
        disease="Asthma",
        category="Respiratory",
        prob_fraction=0.55,
        created_at=datetime(2026, 12, 6, 0, 0, 0),
    )

    res = client.get(
        "/analytics/disease-distribution?start_date=2026-12-01&end_date=2026-12-05",
        headers=ADMIN_HEADERS,
    )
    assert res.status_code == 200
    body = res.json()
    assert body["total_predictions"] == 2
    assert body["date_filter"] == {
        "start_date": "2026-12-01",
        "end_date": "2026-12-05",
        "inclusive": True,
        "timezone": "UTC",
    }
    assert body["disease_distribution"] == [
        {"disease_name": "Malaria", "count": 2, "percentage": 100.0}
    ]

    # Invalid range: start_date > end_date
    bad_range = client.get(
        "/analytics/disease-distribution?start_date=2026-12-10&end_date=2026-12-05",
        headers=ADMIN_HEADERS,
    )
    assert bad_range.status_code == 422

    # Invalid date format
    bad_fmt = client.get(
        "/analytics/summary?start_date=2026-13-45",
        headers=ADMIN_HEADERS,
    )
    assert bad_fmt.status_code == 422


def test_empty_database_and_missing_table_handled_cleanly():
    res = client.get("/analytics/disease-distribution", headers=ADMIN_HEADERS)
    assert res.status_code == 200
    assert res.json()["total_predictions"] == 0
    assert res.json()["disease_distribution"] == []
    assert res.json()["confidence_scores_available"] is False

    sum_res = client.get("/analytics/summary", headers=ADMIN_HEADERS)
    assert sum_res.status_code == 200
    assert sum_res.json()["top_predicted_disease"] == "Not available"
    assert sum_res.json()["average_model_score_percent"] is None

    # Even if table has not been created yet, fail safely with 0 counts
    with test_engine.begin() as conn:
        conn.execute(text("DROP TABLE IF EXISTS disease_predictions"))
    missing_res = client.get("/analytics/disease-distribution", headers=ADMIN_HEADERS)
    assert missing_res.status_code == 200
    assert missing_res.json()["total_predictions"] == 0


def test_null_optional_category_and_missing_confidence_scores_never_fabricated():
    _seed_row(
        disease="Hypertension",
        category=None,
        prob_fraction=None,
        created_at=datetime(2026, 12, 7, 9, 0, 0),
    )
    _seed_row(
        disease="Typhoid",
        category="",
        prob_fraction=None,
        created_at=datetime(2026, 12, 8, 9, 0, 0),
        malformed_json=True,
    )

    res = client.get("/analytics/disease-distribution", headers=ADMIN_HEADERS)
    assert res.status_code == 200
    body = res.json()
    assert body["total_predictions"] == 2
    assert body["confidence_scores_available"] is False
    assert body["confidence_scores_available_count"] == 0
    assert body["confidence_distribution"] == []
    assert body["category_distribution"] == [
        {"category_name": "Not available", "count": 2, "percentage": 100.0}
    ]

    sum_res = client.get("/analytics/summary", headers=ADMIN_HEADERS)
    assert sum_res.status_code == 200
    assert sum_res.json()["average_model_score_percent"] is None


def test_rbac_authorization_and_patient_role_rejected():
    # Unauthenticated -> 401
    assert client.get("/analytics/disease-distribution").status_code == 401
    assert client.get("/analytics/summary").status_code == 401

    # Patient account -> 403 Forbidden
    patient_headers = {"Authorization": "Bearer patient-token"}
    assert client.get("/analytics/disease-distribution", headers=patient_headers).status_code == 403
    assert client.get("/analytics/summary", headers=patient_headers).status_code == 403

    # Inactive account -> 403 Forbidden
    inactive_headers = {"Authorization": "Bearer inactive-admin-token"}
    assert client.get("/analytics/disease-distribution", headers=inactive_headers).status_code == 403

    # Valid oversight roles (`doctor`, `clinic`, `admin`) -> 200
    for token in ("doctor-token", "clinic-token", "admin-token"):
        assert (
            client.get(
                "/analytics/disease-distribution",
                headers={"Authorization": f"Bearer {token}"},
            ).status_code
            == 200
        )


def test_updates_when_new_predictions_added_and_supports_top_n_and_microseconds():
    _seed_row(
        disease="Dengue",
        category="Infectious",
        prob_fraction=0.72,
        created_at=datetime(2026, 12, 10, 23, 59, 59, 999000),
    )
    first_res = client.get(
        "/analytics/disease-distribution?start_date=2026-12-10&end_date=2026-12-10",
        headers=ADMIN_HEADERS,
    )
    assert first_res.status_code == 200
    assert first_res.json()["total_predictions"] == 1

    # Add two new prediction records on later dates without modifying old ones
    _seed_row(
        disease="Influenza",
        category="Respiratory",
        prob_fraction=0.81,
        created_at=datetime(2026, 12, 11, 10, 0, 0),
    )
    _seed_row(
        disease="Migraine",
        category="Neurological",
        prob_fraction=0.52,
        created_at=datetime(2026, 12, 12, 10, 0, 0),
    )

    refreshed = client.get("/analytics/disease-distribution?top_n=2", headers=ADMIN_HEADERS)
    assert refreshed.status_code == 200
    body = refreshed.json()
    assert body["total_predictions"] == 3
    assert body["distinct_diseases"] == 3
    assert len(body["disease_distribution"]) == 2
    assert round(sum(d["percentage"] for d in client.get("/analytics/disease-distribution", headers=ADMIN_HEADERS).json()["disease_distribution"]), 1) in (99.9, 100.0)
