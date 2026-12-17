from datetime import datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models import DiseasePrediction, RiskAssessment, SymptomAssessment, User

engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
Session = sessionmaker(bind=engine)
ADMIN = {"Authorization": "Bearer a"}
PATIENT = {"Authorization": "Bearer p"}


def override():
    db = Session()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(autouse=True)
def fresh_db():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    app.dependency_overrides[get_db] = override
    db = Session()
    db.add_all([User(email="a", role="admin", api_token="a"),
                User(email="p", role="patient", api_token="p")])
    db.commit(); db.close()
    yield
    app.dependency_overrides.clear()


client = TestClient(app)


def seed():
    db = Session()
    db.add_all([
        SymptomAssessment(created_at=datetime(2026, 12, 1, 0, 0)),
        SymptomAssessment(created_at=datetime(2026, 12, 14, 23, 59)),
        SymptomAssessment(created_at=datetime(2026, 11, 30, 23, 59)),
        DiseasePrediction(created_at=datetime(2026, 12, 5)),
        RiskAssessment(created_at=datetime(2026, 12, 15)),
    ])
    db.commit(); db.close()


def test_empty_tables_return_zero():
    r = client.get("/analytics/summary", headers=ADMIN)
    assert r.status_code == 200
    assert r.json() == {"total_users": 2, "total_symptom_assessments": 0,
                        "total_disease_predictions": 0, "total_risk_assessments": 0}


def test_no_filters_counts_everything():
    seed()
    assert client.get("/analytics/summary", headers=ADMIN).json() == {
        "total_users": 2, "total_symptom_assessments": 3,
        "total_disease_predictions": 1, "total_risk_assessments": 1}


def test_date_filter_inclusive_boundaries_and_users_unfiltered():
    seed()
    r = client.get("/analytics/summary?start_date=2026-12-01&end_date=2026-12-14", headers=ADMIN)
    assert r.json() == {"total_users": 2, "total_symptom_assessments": 2,
                        "total_disease_predictions": 1, "total_risk_assessments": 0}


def test_invalid_date_format_422():
    assert client.get("/analytics/summary?start_date=12-01-2026", headers=ADMIN).status_code == 422


def test_start_after_end_400():
    r = client.get("/analytics/summary?start_date=2026-12-14&end_date=2026-12-01", headers=ADMIN)
    assert r.status_code == 400


def test_unauthenticated_401_and_non_admin_403():
    assert client.get("/analytics/summary").status_code == 401
    assert client.get("/analytics/summary", headers=PATIENT).status_code == 403


def test_health_still_works():
    assert client.get("/health").status_code == 200
