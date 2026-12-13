from sqlalchemy import text
from backend.database.connection import engine


def migrate_health_reports():
    with engine.begin() as connection:

        connection.execute(text("""
            CREATE TABLE IF NOT EXISTS health_reports (
                id SERIAL PRIMARY KEY,
                user_id INTEGER NOT NULL
                    REFERENCES users(id),
                patient_symptom_id INTEGER NOT NULL
                    REFERENCES patient_symptoms(id),
                report_title VARCHAR(150) NOT NULL,
                report_data TEXT NOT NULL,
                created_at TIMESTAMP WITH TIME ZONE
                    NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """))

        connection.execute(text("""
            CREATE INDEX IF NOT EXISTS ix_health_reports_user_id
            ON health_reports(user_id)
        """))

        connection.execute(text("""
            CREATE INDEX IF NOT EXISTS ix_health_reports_patient_symptom_id
            ON health_reports(patient_symptom_id)
        """))

    print("Health reports migration completed successfully!")


if __name__ == "__main__":
    migrate_health_reports()
