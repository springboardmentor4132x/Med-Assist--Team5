"""
Migration script for Module 5: Treatment Recommendation tables.

Uses SQLAlchemy metadata.create_all so it works across both PostgreSQL and SQLite
without overwriting or altering existing tables.
"""

from backend.database.connection import engine
from backend.database.models import (
    Base,
    RecommendationKnowledgeBase,
    TreatmentRecommendationSession,
    UserRecommendation,
)


def migrate_recommendations() -> None:
    """Create Module 5 recommendation tables if they do not already exist."""
    Base.metadata.create_all(
        bind=engine,
        tables=[
            RecommendationKnowledgeBase.__table__,
            UserRecommendation.__table__,
            TreatmentRecommendationSession.__table__,
        ],
    )
    print("Module 5 recommendation tables migration completed successfully!")


if __name__ == "__main__":
    migrate_recommendations()
