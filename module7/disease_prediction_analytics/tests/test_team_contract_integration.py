"""
Isolated Team Contract & Integration-Readiness Tests for Module 7 Member 2.

Simulates the exact inspected MedAssist AI host architecture (`backend.database.models`,
`backend.services.security`, and existing router prefixes `/admin`, `/doctor`, `/clinic`,
`/health-reports`, `/predict-diseases`) in-memory inside `Med-Assist--Team5-module7`
without modifying any team repository or creating duplicate production models.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import importlib
import json
import sys
import types

from fastapi import APIRouter, FastAPI, Header, HTTPException, status
from fastapi.testclient import TestClient
import jwt
import pytest
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    create_engine,
    select,
)
from sqlalchemy.dialects import postgresql
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy.pool import StaticPool

SECRET_KEY = "medassist_module7_isolated_integration_test_key_123456"
ALGORITHM = "HS256"


def _build_simulated_backend_modules(engine, SessionLocal):
    """Creates ephemeral `backend.*` test modules matching inspected team signatures."""
    SimBase = declarative_base()

    def _utc_now_naive() -> datetime:
        return datetime.now(timezone.utc).replace(tzinfo=None)

    class User(SimBase):
        __tablename__ = "users"
        id = Column(Integer, primary_key=True)
        full_name = Column(String(100), nullable=False)
        email = Column(String(150), unique=True, nullable=False)
        hashed_password = Column(String(255), nullable=False)
        role = Column(String(20), default="patient", nullable=False)
        is_active = Column(Boolean, default=True, nullable=False)
        created_at = Column(DateTime, default=_utc_now_naive)

    class PatientSymptom(SimBase):
        __tablename__ = "patient_symptoms"
        id = Column(Integer, primary_key=True)
        user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
        age = Column(Integer, nullable=False)
        gender = Column(String(30))
        symptoms = Column(Text, nullable=False)
        duration_days = Column(Integer, nullable=False)
        created_at = Column(DateTime, default=_utc_now_naive)

    class DiseasePrediction(SimBase):
        __tablename__ = "disease_predictions"
        id = Column(Integer, primary_key=True)
        user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
        patient_symptom_id = Column(Integer, ForeignKey("patient_symptoms.id"), nullable=True)
        predicted_disease = Column(String(150), nullable=False)
        confidence_tier = Column(String(80), nullable=True)
        category = Column(String(120), nullable=True)
        top_predictions_json = Column(Text, nullable=False, default="[]")
        notice = Column(Text, nullable=True)
        prediction_payload_json = Column(Text, nullable=False)
        created_at = Column(DateTime, default=_utc_now_naive, nullable=False)

    def get_db():
        db = SessionLocal()
        try:
            yield db
        finally:
            db.close()

    def get_current_user(
        authorization: str | None = Header(default=None),
    ):
        if not authorization or not authorization.startswith("Bearer "):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Not authenticated",
            )
        token = authorization.removeprefix("Bearer ").strip()
        try:
            payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
            user_id = int(payload.get("sub"))
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired token",
            )
        db = SessionLocal()
        try:
            user = db.query(User).filter(User.id == user_id).first()
        finally:
            db.close()
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found",
            )
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Your account is inactive. Please contact the administrator.",
            )
        return user

    backend_pkg = types.ModuleType("backend")
    database_pkg = types.ModuleType("backend.database")
    models_mod = types.ModuleType("backend.database.models")
    models_mod.Base = SimBase
    models_mod.User = User
    models_mod.PatientSymptom = PatientSymptom
    models_mod.DiseasePrediction = DiseasePrediction

    services_pkg = types.ModuleType("backend.services")
    security_mod = types.ModuleType("backend.services.security")
    security_mod.get_db = get_db
    security_mod.get_current_user = get_current_user

    return {
        "SimBase": SimBase,
        "User": User,
        "DiseasePrediction": DiseasePrediction,
        "modules": {
            "backend": backend_pkg,
            "backend.database": database_pkg,
            "backend.database.models": models_mod,
            "backend.services": services_pkg,
            "backend.services.security": security_mod,
        },
    }


@pytest.fixture
def integrated_host():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    sim = _build_simulated_backend_modules(engine, SessionLocal)

    saved_modules = {name: sys.modules.get(name) for name in sim["modules"]}
    sys.modules.update(sim["modules"])

    analytics_service_mod = importlib.reload(
        importlib.import_module(
            "module7.disease_prediction_analytics.backend.services.prediction_analytics_service"
        )
    )
    analytics_routes_mod = importlib.reload(
        importlib.import_module(
            "module7.disease_prediction_analytics.backend.routes.disease_analytics"
        )
    )

    sim["SimBase"].metadata.create_all(bind=engine)

    # Seed users matching MedAssist AI roles
    db = SessionLocal()
    try:
        db.add_all(
            [
                sim["User"](id=1, full_name="Admin One", email="admin@m7.org", hashed_password="x", role="admin", is_active=True),
                sim["User"](id=2, full_name="Dr. Two", email="doc@m7.org", hashed_password="x", role="doctor", is_active=True),
                sim["User"](id=3, full_name="Clinic Three", email="clinic@m7.org", hashed_password="x", role="clinic", is_active=True),
                sim["User"](id=4, full_name="Patient Four", email="pat@m7.org", hashed_password="x", role="patient", is_active=True),
                sim["User"](id=5, full_name="Inactive Admin", email="old@m7.org", hashed_password="x", role="admin", is_active=False),
            ]
        )
        db.commit()
    finally:
        db.close()

    # Build a host FastAPI app matching existing backend/main.py router prefixes
    host_app = FastAPI(title="MedAssist AI - Simulated Host Integration")
    for prefix, tag in [
        ("/auth", "Auth"),
        ("/profile", "Profile"),
        ("/admin", "Admin"),
        ("/doctor", "Doctor"),
        ("/clinic", "Clinic"),
        ("/health-reports", "Module 6"),
    ]:
        r = APIRouter(prefix=prefix, tags=[tag])

        @r.get("/ping")
        def _ping():
            return {"ok": True}

        host_app.include_router(r)

    @host_app.post("/predict-diseases")
    def _stub_predict():
        return {"ok": True}

    host_app.include_router(analytics_routes_mod.router)

    yield {
        "app": host_app,
        "client": TestClient(host_app),
        "engine": engine,
        "SessionLocal": SessionLocal,
        "SimBase": sim["SimBase"],
        "DiseasePrediction": sim["DiseasePrediction"],
        "service": analytics_service_mod,
        "routes": analytics_routes_mod,
    }

    for name, orig in saved_modules.items():
        if orig is None:
            sys.modules.pop(name, None)
        else:
            sys.modules[name] = orig
    importlib.reload(
        importlib.import_module(
            "module7.disease_prediction_analytics.backend.services.prediction_analytics_service"
        )
    )
    importlib.reload(
        importlib.import_module(
            "module7.disease_prediction_analytics.backend.routes.disease_analytics"
        )
    )


def _jwt_headers(user_id: int, role: str) -> dict:
    token = jwt.encode(
        {
            "sub": str(user_id),
            "role": role,
            "exp": datetime.now(timezone.utc) + timedelta(minutes=30),
        },
        SECRET_KEY,
        algorithm=ALGORITHM,
    )
    return {"Authorization": f"Bearer {token}"}


def test_router_mounts_without_duplicate_paths_and_uses_orm_path(integrated_host):
    app = integrated_host["app"]
    openapi_paths = app.openapi()["paths"]
    assert "/analytics/disease-distribution" in openapi_paths
    assert "/analytics/summary" in openapi_paths
    assert "get" in openapi_paths["/analytics/disease-distribution"]
    assert "get" in openapi_paths["/analytics/summary"]
    assert "/admin/ping" in openapi_paths
    assert "/health-reports/ping" in openapi_paths

    # Confirm ORM path resolves to exact `DiseasePrediction` ORM table
    db = integrated_host["SessionLocal"]()
    try:
        cols = integrated_host["service"]._resolve_prediction_columns(db)
        assert cols is not None
        assert cols.predicted_disease is integrated_host["DiseasePrediction"].predicted_disease
    finally:
        db.close()


def test_orm_records_matching_module3_persist_format_and_pyjwt_rbac(integrated_host):
    DiseasePrediction = integrated_host["DiseasePrediction"]
    client = integrated_host["client"]
    db = integrated_host["SessionLocal"]()
    try:
        payload_1 = {
            "prediction": "Influenza",
            "predicted_disease": "Influenza",
            "confidence": "Experimental Model Score",
            "category": "Respiratory",
            "primary_prediction": {
                "disease": "Influenza",
                "raw_model_probability": 0.785,
                "probability_percent": "78.5%",
                "confidence_tier": "Experimental Model Score",
                "category": "Respiratory",
            },
            "top_predictions": [
                {
                    "disease": "Influenza",
                    "raw_model_probability": 0.785,
                    "probability_percent": "78.5%",
                    "confidence_tier": "Experimental Model Score",
                    "category": "Respiratory",
                }
            ],
            "patient_name": "Confidential Patient A",
        }
        payload_2 = {
            "prediction": "Migraine",
            "predicted_disease": "Migraine",
            "confidence": "Experimental Model Score",
            "category": "Neurological",
            "primary_prediction": {
                "disease": "Migraine",
                "raw_model_probability": 0.44,
                "probability_percent": "44.0%",
            },
            "top_predictions": [
                {"disease": "Migraine", "raw_model_probability": 0.44}
            ],
        }
        db.add_all(
            [
                DiseasePrediction(
                    user_id=4,
                    patient_symptom_id=None,
                    predicted_disease="Influenza",
                    confidence_tier="Experimental Model Score",
                    category="Respiratory",
                    top_predictions_json=json.dumps(payload_1["top_predictions"]),
                    notice="Educational demo only",
                    prediction_payload_json=json.dumps(payload_1),
                    created_at=datetime(2026, 12, 14, 8, 30, 0),
                ),
                DiseasePrediction(
                    user_id=4,
                    patient_symptom_id=None,
                    predicted_disease="Migraine",
                    confidence_tier="Experimental Model Score",
                    category="Neurological",
                    top_predictions_json=json.dumps(payload_2["top_predictions"]),
                    notice="Educational demo only",
                    prediction_payload_json=json.dumps(payload_2),
                    created_at=datetime(2026, 12, 15, 19, 15, 0),
                ),
            ]
        )
        db.commit()
    finally:
        db.close()

    # PyJWT auth & RBAC verification matching security.py contract
    assert client.get("/analytics/disease-distribution").status_code == 401
    assert client.get("/analytics/disease-distribution", headers={"Authorization": "Bearer bad.jwt"}).status_code == 401
    assert client.get("/analytics/disease-distribution", headers=_jwt_headers(999, "admin")).status_code == 401
    assert client.get("/analytics/disease-distribution", headers=_jwt_headers(5, "admin")).status_code == 403
    assert client.get("/analytics/disease-distribution", headers=_jwt_headers(4, "patient")).status_code == 403

    for uid, role in [(1, "admin"), (2, "doctor"), (3, "clinic")]:
        res = client.get("/analytics/disease-distribution", headers=_jwt_headers(uid, role))
        assert res.status_code == 200
        body = res.json()
        assert body["total_predictions"] == 2
        assert body["confidence_scores_available_count"] == 2
        assert "Confidential Patient A" not in res.text

    sum_res = client.get(
        "/analytics/summary?start_date=2026-12-14&end_date=2026-12-14",
        headers=_jwt_headers(1, "admin"),
    )
    assert sum_res.status_code == 200
    assert sum_res.json()["total_predictions"] == 1
    assert sum_res.json()["average_model_score_percent"] == 78.5


def test_orm_mode_on_unmigrated_db_without_table_and_postgresql_sql_compile(integrated_host):
    # Simulates mounting into baseline integration/team5-complete-project BEFORE migration
    integrated_host["DiseasePrediction"].__table__.drop(bind=integrated_host["engine"])
    res = integrated_host["client"].get(
        "/analytics/disease-distribution",
        headers=_jwt_headers(1, "admin"),
    )
    assert res.status_code == 200
    assert res.json()["total_predictions"] == 0

    # Verify PostgreSQL dialect SQL compilation of date-filtered query
    DiseasePrediction = integrated_host["DiseasePrediction"]
    start_dt, end_dt, _ = integrated_host["service"].validate_date_range(
        datetime(2026, 12, 1).date(),
        datetime(2026, 12, 5).date(),
    )
    stmt = select(DiseasePrediction.predicted_disease).where(
        DiseasePrediction.created_at >= start_dt,
        DiseasePrediction.created_at <= end_dt,
    )
    compiled = str(stmt.compile(dialect=postgresql.dialect()))
    assert "disease_predictions.created_at >=" in compiled
    assert "disease_predictions.created_at <=" in compiled
