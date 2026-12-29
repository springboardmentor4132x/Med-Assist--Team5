
import json
import unittest
from datetime import datetime

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.database.models import (
    Base,
    User,
    PatientSymptom,
    RiskAssessment,
    EmergencyAssessment,
    HealthReport,
)
from backend.routes import admin
from backend.services import security


# --------------------------------------------------
# ISOLATED SQLITE TEST DATABASE
# --------------------------------------------------

engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

TestingSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)

Base.metadata.create_all(bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


CURRENT_ROLE = "admin"


def override_current_user():
    return User(
        id=1,
        full_name="Test User",
        email="test@example.com",
        hashed_password="test",
        role=CURRENT_ROLE,
        is_active=True,
    )


test_app = FastAPI()
test_app.include_router(admin.router)

test_app.dependency_overrides[admin.get_db] = override_get_db
test_app.dependency_overrides[security.get_current_user] = (
    override_current_user
)

client = TestClient(test_app)


# --------------------------------------------------
# TEST HELPERS
# --------------------------------------------------

def clear_database():
    db = TestingSessionLocal()
    try:
        for model in [
            HealthReport,
            EmergencyAssessment,
            RiskAssessment,
            PatientSymptom,
            User,
        ]:
            db.query(model).delete()
        db.commit()
    finally:
        db.close()


def add_user(role="patient", created_at=None):
    db = TestingSessionLocal()
    try:
        user = User(
            full_name=f"Test {role}",
            email=f"{role}@example.com",
            hashed_password="test",
            role=role,
            is_active=True,
            created_at=created_at or datetime(2026, 12, 20),
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        return user.id
    finally:
        db.close()


def add_symptom(user_id, symptoms, created_at=None):
    db = TestingSessionLocal()
    try:
        record = PatientSymptom(
            user_id=user_id,
            age=30,
            gender="Other",
            symptoms=symptoms,
            duration_days=2,
            created_at=created_at or datetime(2026, 12, 20),
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        return record.id
    finally:
        db.close()


def add_risk(user_id, symptom_id, severity="Severe",
             score=75.0, category="High", emergency=True):
    db = TestingSessionLocal()
    try:
        record = RiskAssessment(
            user_id=user_id,
            patient_symptom_id=symptom_id,
            severity_level=severity,
            risk_score=score,
            risk_category=category,
            emergency_flag=emergency,
        )
        db.add(record)
        db.commit()
    finally:
        db.close()


def add_emergency(user_id, symptom_id, detected=True, level="URGENT"):
    db = TestingSessionLocal()
    try:
        record = EmergencyAssessment(
            user_id=user_id,
            patient_symptom_id=symptom_id,
            submitted_symptoms="chest pain",
            emergency_detected=detected,
            emergency_level=level,
            matched_symptoms='["chest pain"]',
            message="Test emergency assessment",
        )
        db.add(record)
        db.commit()
    finally:
        db.close()


def add_report(user_id, symptom_id, report_data):
    db = TestingSessionLocal()
    try:
        report = HealthReport(
            user_id=user_id,
            patient_symptom_id=symptom_id,
            report_title="Test Health Report",
            report_data=report_data,
        )
        db.add(report)
        db.commit()
    finally:
        db.close()


# --------------------------------------------------
# TEST CASES
# --------------------------------------------------

class TestAdminAnalytics(unittest.TestCase):

    def setUp(self):
        global CURRENT_ROLE
        CURRENT_ROLE = "admin"
        clear_database()

    def test_admin_can_access_summary(self):
        user_id = add_user()
        symptom_id = add_symptom(user_id, '["Fever"]')
        add_risk(user_id, symptom_id)
        add_emergency(user_id, symptom_id)

        response = client.get("/admin/analytics/summary")

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["total_users"], 1)
        self.assertEqual(data["total_patients"], 1)
        self.assertEqual(data["total_symptom_assessments"], 1)
        self.assertEqual(data["total_risk_assessments"], 1)
        self.assertEqual(data["total_emergency_assessments"], 1)

    def test_non_admin_roles_are_rejected(self):
        global CURRENT_ROLE

        for role in ["patient", "doctor", "clinic", "user", ""]:
            with self.subTest(role=role):
                CURRENT_ROLE = role
                response = client.get("/admin/analytics/summary")
                self.assertEqual(response.status_code, 403)

    def test_summary_date_filter(self):
        add_user(created_at=datetime(2026, 12, 20))
        add_user(role="doctor", created_at=datetime(2026, 12, 25))

        response = client.get(
            "/admin/analytics/summary",
            params={
                "start_date": "2026-12-19",
                "end_date": "2026-12-21",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["total_users"], 1)

    def test_summary_rejects_invalid_date_range(self):
        response = client.get(
            "/admin/analytics/summary",
            params={
                "start_date": "2026-12-25",
                "end_date": "2026-12-20",
            },
        )
        self.assertEqual(response.status_code, 422)

    def test_disease_distribution_counts_valid_predictions(self):
        user_id = add_user()
        symptom_id = add_symptom(user_id, '["Fever"]')

        report_data = {
            "prediction": {
                "prediction_result": {
                    "primary_prediction": {
                        "disease": "Influenza",
                        "probability": 0.75,
                    }
                }
            }
        }

        add_report(user_id, symptom_id, json.dumps(report_data))
        add_report(user_id, symptom_id, "invalid-json")

        response = client.get(
            "/admin/analytics/disease-distribution"
        )

        self.assertEqual(response.status_code, 200)
        data = response.json()

        self.assertEqual(data["total_reports"], 2)
        self.assertEqual(data["valid_predictions"], 1)
        self.assertEqual(data["invalid_predictions"], 1)
        self.assertEqual(
            data["disease_distribution"][0]["disease"],
            "Influenza",
        )
        self.assertEqual(
            data["disease_distribution"][0]["percentage"],
            100.0,
        )

    def test_disease_distribution_empty_database(self):
        response = client.get(
            "/admin/analytics/disease-distribution"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["total_reports"], 0)
        self.assertEqual(
            response.json()["disease_distribution"],
            [],
        )

    def test_symptom_trends_normalizes_duplicate_symptoms(self):
        user_id = add_user()

        add_symptom(
            user_id,
            '["Fever", " fever ", "COUGH"]',
        )

        response = client.get("/admin/analytics/symptom-trends")

        self.assertEqual(response.status_code, 200)
        data = response.json()

        self.assertEqual(data["total_assessments"], 1)
        self.assertEqual(data["valid_assessments"], 1)
        self.assertEqual(data["unique_symptoms"], 2)

        counts = {
            item["symptom"]: item["count"]
            for item in data["frequent_symptoms"]
        }

        self.assertEqual(counts["fever"], 1)
        self.assertEqual(counts["cough"], 1)

    def test_symptom_trends_empty_database(self):
        response = client.get("/admin/analytics/symptom-trends")

        self.assertEqual(response.status_code, 200)
        data = response.json()

        self.assertEqual(data["total_assessments"], 0)
        self.assertEqual(data["valid_assessments"], 0)
        self.assertEqual(data["frequent_symptoms"], [])

    def test_symptom_trends_counts_invalid_records(self):
        user_id = add_user()
        add_symptom(user_id, "not-valid-json")

        response = client.get("/admin/analytics/symptom-trends")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["invalid_records"], 1)

    def test_healthcare_insights_reports_risk_and_emergency(self):
        user_id = add_user()
        symptom_id = add_symptom(user_id, '["Chest Pain"]')

        add_risk(
            user_id,
            symptom_id,
            severity="Severe",
            score=75,
            category="High",
            emergency=True,
        )

        add_emergency(
            user_id,
            symptom_id,
            detected=True,
            level="URGENT",
        )

        response = client.get(
            "/admin/analytics/healthcare-insights"
        )

        self.assertEqual(response.status_code, 200)
        data = response.json()

        self.assertEqual(data["total_risk_assessments"], 1)
        self.assertEqual(data["risk_severity_distribution"]["Severe"], 1)
        self.assertEqual(data["risk_category_distribution"]["High"], 1)
        self.assertEqual(data["risk_emergency_flags"]["detected"], 1)
        self.assertEqual(data["risk_score_statistics"]["average_score"], 75.0)

        self.assertEqual(data["total_emergency_assessments"], 1)
        self.assertEqual(data["emergency_detected"], 1)
        self.assertEqual(data["emergency_level_distribution"]["URGENT"], 1)

    def test_healthcare_insights_empty_database(self):
        response = client.get(
            "/admin/analytics/healthcare-insights"
        )

        self.assertEqual(response.status_code, 200)
        data = response.json()

        self.assertEqual(data["total_risk_assessments"], 0)
        self.assertEqual(data["total_emergency_assessments"], 0)
        self.assertIsNone(
            data["risk_score_statistics"]["average_score"]
        )

    def test_healthcare_insights_separates_emergency_flags(self):
        user_id = add_user()
        symptom_id = add_symptom(user_id, '["Fever"]')

        add_risk(
            user_id,
            symptom_id,
            emergency=True,
        )

        add_emergency(
            user_id,
            symptom_id,
            detected=False,
            level="NORMAL",
        )

        response = client.get(
            "/admin/analytics/healthcare-insights"
        )

        data = response.json()

        self.assertEqual(
            data["risk_emergency_flags"]["detected"],
            1,
        )
        self.assertEqual(data["emergency_detected"], 0)
        self.assertEqual(data["emergency_not_detected"], 1)

    def test_system_performance_returns_metrics(self):
        response = client.get(
            "/admin/analytics/system-performance"
        )

        self.assertEqual(response.status_code, 200)
        data = response.json()

        self.assertEqual(data["monitoring_status"], "active")
        self.assertIn("performance_metrics", data)
        self.assertIn(
            "total_requests",
            data["performance_metrics"],
        )
        self.assertIn(
            "endpoint_statistics",
            data["performance_metrics"],
        )

    def test_system_performance_rejects_non_admin(self):
        global CURRENT_ROLE
        CURRENT_ROLE = "patient"

        response = client.get(
            "/admin/analytics/system-performance"
        )

        self.assertEqual(response.status_code, 403)


if __name__ == "__main__":
    unittest.main()
