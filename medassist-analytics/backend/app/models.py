"""STAND-IN models. In your real project, DELETE this file and import your
existing User, SymptomAssessment, DiseasePrediction, RiskAssessment models
in app/routers/analytics.py (see the MAPPING block there)."""
from datetime import datetime
from sqlalchemy import Column, DateTime, Integer, String
from .database import Base


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    email = Column(String, unique=True, nullable=False)
    role = Column(String, default="patient", nullable=False)
    api_token = Column(String, unique=True)  # demo auth only
    created_at = Column(DateTime, default=datetime.utcnow)


class SymptomAssessment(Base):
    __tablename__ = "symptom_assessments"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)


class DiseasePrediction(Base):
    __tablename__ = "disease_predictions"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)


class RiskAssessment(Base):
    __tablename__ = "risk_assessments"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
