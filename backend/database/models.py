
from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    DateTime,
    ForeignKey,
    Boolean,
    Float,
    UniqueConstraint,
)
from sqlalchemy.orm import declarative_base
from datetime import datetime, timezone

Base = declarative_base()


class PatientSymptom(Base):
    __tablename__ = "patient_symptoms"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    age = Column(Integer, nullable=False)
    gender = Column(String(30))
    symptoms = Column(Text, nullable=False)
    duration_days = Column(Integer, nullable=False)
    blood_pressure = Column(String(30), nullable=True)
    cholesterol_level = Column(String(30), nullable=True)
    additional_notes = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(100), nullable=False)
    email = Column(String(150), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(20), default="patient", nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    specialization = Column(String(120), nullable=True)
    license_number = Column(String(100), nullable=True)
    years_of_experience = Column(Integer, nullable=True)


class RevokedToken(Base):
    __tablename__ = "revoked_tokens"

    id = Column(Integer, primary_key=True, index=True)
    token_hash = Column(String(64), unique=True, nullable=False)
    revoked_at = Column(DateTime, default=datetime.utcnow)


class DoctorPatientAssignment(Base):
    __tablename__ = "doctor_patient_assignments"

    id = Column(Integer, primary_key=True, index=True)
    doctor_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False,
        index=True,
    )
    patient_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False,
        index=True,
    )
    assigned_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    __table_args__ = (
        UniqueConstraint(
            "doctor_id",
            "patient_id",
            name="uq_doctor_patient_assignment",
        ),
    )


class ClinicalRecordDoctorAssignment(Base):
    __tablename__ = "clinical_record_doctor_assignments"

    id = Column(Integer, primary_key=True, index=True)

    patient_symptom_id = Column(
        Integer,
        ForeignKey("patient_symptoms.id"),
        nullable=False,
        unique=True,
        index=True,
    )

    patient_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False,
        index=True,
    )

    doctor_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False,
        index=True,
    )

    assigned_at = Column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )

    emergency_follow_up = Column(
        Boolean,
        default=False,
        nullable=False,
    )



class ClinicDoctorAssignment(Base):
    __tablename__ = "clinic_doctor_assignments"

    id = Column(Integer, primary_key=True, index=True)

    clinic_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False,
        index=True,
    )

    doctor_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False,
        index=True,
    )

    assigned_at = Column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )

    __table_args__ = (
        UniqueConstraint(
            "clinic_id",
            "doctor_id",
            name="uq_clinic_doctor_assignment",
        ),
    )

class EmergencyAssessment(Base):
    __tablename__ = "emergency_assessments"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=True,
        index=True,
    )

    patient_symptom_id = Column(
        Integer,
        ForeignKey("patient_symptoms.id"),
        nullable=True,
    )

    submitted_symptoms = Column(Text, nullable=False)
    emergency_detected = Column(Boolean, nullable=False)
    emergency_level = Column(String(20), nullable=False)
    matched_symptoms = Column(Text, nullable=False)
    message = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class RiskAssessment(Base):
    __tablename__ = "risk_assessments"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False,
        index=True,
    )

    patient_symptom_id = Column(
        Integer,
        ForeignKey("patient_symptoms.id"),
        nullable=False,
    )

    severity_level = Column(String(20), nullable=False)
    risk_score = Column(Float, nullable=True)
    risk_category = Column(String(20), nullable=True)
    emergency_flag = Column(Boolean, nullable=False)
    assessment_details = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

class RecommendationKnowledgeBase(Base):
    """Structured knowledge base for Module 5 recommendations."""

    __tablename__ = "recommendation_knowledge_base"

    recommendation_id = Column(Integer, primary_key=True, index=True)
    condition_name = Column(String(120), nullable=False, index=True)
    recommendation_type = Column(
        String(40),
        nullable=False,
        default="preventive_care",
        index=True,
    )
    recommendation_text = Column(Text, nullable=False)
    relevance_reason = Column(Text, nullable=False)
    source = Column(String(255), nullable=False)
    is_active = Column(Boolean, nullable=False, default=True, index=True)
    created_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    __table_args__ = (
        UniqueConstraint(
            "condition_name",
            "recommendation_type",
            "recommendation_text",
            name="uq_kb_condition_type_text",
        ),
    )


class PreventiveCareRecord(Base):
    """Stores generated preventive care suggestions for a user assessment."""

    __tablename__ = "preventive_care_assessments"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False,
        index=True,
    )
    assessment_id = Column(
        Integer,
        ForeignKey("patient_symptoms.id"),
        nullable=True,
        index=True,
    )
    identified_concerns = Column(Text, nullable=False, default="[]")
    prediction_status = Column(String(50), nullable=False)
    emergency_detected = Column(Boolean, nullable=False, default=False)
    suggestions_json = Column(Text, nullable=False, default="[]")
    status_message = Column(Text, nullable=False)
    created_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )


class HealthReport(Base):
    """Stores generated patient health report snapshots for Module 6."""

    __tablename__ = "health_reports"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False,
        index=True,
    )

    patient_symptom_id = Column(
        Integer,
        ForeignKey("patient_symptoms.id"),
        nullable=False,
        index=True,
    )

    report_title = Column(String(150), nullable=False)
    report_data = Column(Text, nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
