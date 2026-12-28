
from typing import Optional

from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from fastapi import HTTPException, status

from backend.database.models import User
from backend.app.models.profile import PatientProfile
from backend.app.schemas.profile import ProfileUpdate


class PatientProfileService:

    @staticmethod
    def get_profile_by_user_id(
        db: Session,
        user_id: int
    ) -> Optional[PatientProfile]:

        return db.query(PatientProfile).filter(
            PatientProfile.user_id == user_id
        ).first()

    @staticmethod
    def get_or_initialize_profile(
        db: Session,
        user_id: int,
        email: str,
        full_name: str
    ) -> PatientProfile:

        profile = PatientProfileService.get_profile_by_user_id(
            db, user_id
        )

        if profile:
            return profile

        new_profile = PatientProfile(
            user_id=user_id,
            email=email,
            full_name=full_name
        )

        try:
            db.add(new_profile)
            db.commit()
            db.refresh(new_profile)
            return new_profile

        except IntegrityError:
            db.rollback()

            existing = PatientProfileService.get_profile_by_user_id(
                db, user_id
            )

            if existing:
                return existing

            raise HTTPException(
                status_code=409,
                detail="Profile already exists or email is already registered."
            )

        except Exception:
            db.rollback()
            raise

    @staticmethod
    def update_profile(
        db: Session,
        user_id: int,
        profile_update: ProfileUpdate
    ) -> PatientProfile:

        profile = PatientProfileService.get_profile_by_user_id(
            db, user_id
        )

        if not profile:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Patient profile not found."
            )

        user = db.query(User).filter(
            User.id == user_id
        ).first()

        if not user or user.role.lower() != "patient":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Patient account required."
            )

        update_data = profile_update.model_dump(exclude_unset=True)

        new_email = update_data.get("email")

        if new_email:
            new_email = str(new_email).strip().lower()

            existing_user = db.query(User).filter(
                User.email == new_email,
                User.id != user_id
            ).first()

            existing_profile = db.query(PatientProfile).filter(
                PatientProfile.email == new_email,
                PatientProfile.user_id != user_id
            ).first()

            if existing_user or existing_profile:
                raise HTTPException(
                    status_code=409,
                    detail="Email is already registered."
                )

            update_data["email"] = new_email

        try:
            for field, value in update_data.items():
                if field in ("full_name", "email"):
                    setattr(user, field, value)

                setattr(profile, field, value)

            db.commit()
            db.refresh(profile)

            return profile

        except IntegrityError:
            db.rollback()
            raise HTTPException(
                status_code=409,
                detail="Email is already registered."
            )

        except Exception:
            db.rollback()
            raise HTTPException(
                status_code=500,
                detail="Failed to update patient profile."
            )
