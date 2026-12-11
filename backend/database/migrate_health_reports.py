"""
Safe idempotent migration script for Module 6 Health Reports & Module 3 Disease Prediction persistence.
Creates missing tables without deleting or resetting existing patient data.
"""

from sqlalchemy import text

from backend.app.models.profile import PatientProfile  # noqa: F401
from backend.database.connection import engine
from backend.database.models import Base


def run_migration() -> None:
    Base.metadata.create_all(bind=engine)
    with engine.begin() as conn:
        conn.execute(
            text(
                "ALTER TABLE users ADD COLUMN IF NOT EXISTS "
                "is_active BOOLEAN NOT NULL DEFAULT TRUE"
            )
        )
        conn.execute(
            text(
                "ALTER TABLE health_reports ADD COLUMN IF NOT EXISTS "
                "disease_prediction_id INTEGER REFERENCES disease_predictions(id)"
            )
        )
        conn.execute(
            text(
                "ALTER TABLE health_reports ADD COLUMN IF NOT EXISTS "
                "lifestyle_advice_id INTEGER"
            )
        )
        conn.execute(
            text(
                "ALTER TABLE health_reports ADD COLUMN IF NOT EXISTS "
                "healthcare_recommendation_id INTEGER"
            )
        )
        conn.execute(
            text(
                "ALTER TABLE health_reports ADD COLUMN IF NOT EXISTS "
                "follow_up_guidance_id INTEGER"
            )
        )
    print("Health reports and disease predictions tables verified/created successfully!")


if __name__ == "__main__":
    run_migration()
