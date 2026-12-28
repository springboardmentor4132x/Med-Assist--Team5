from sqlalchemy import text
from backend.database.connection import engine


def migrate_doctor_profile():
    with engine.begin() as connection:
        connection.execute(text("""
            ALTER TABLE users
            ADD COLUMN IF NOT EXISTS specialization VARCHAR(120)
        """))

        connection.execute(text("""
            ALTER TABLE users
            ADD COLUMN IF NOT EXISTS license_number VARCHAR(100)
        """))

        connection.execute(text("""
            ALTER TABLE users
            ADD COLUMN IF NOT EXISTS years_of_experience INTEGER
        """))

    print("Doctor profile migration completed successfully!")


if __name__ == "__main__":
    migrate_doctor_profile()
