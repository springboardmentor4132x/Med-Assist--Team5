
from fastapi import APIRouter, HTTPException, status, Depends
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError

from backend.database.connection import SessionLocal
from backend.database.models import User, RevokedToken
from backend.app.models.profile import PatientProfile
from backend.schemas.user_schema import UserRegister, UserLogin
from backend.services.security import (
    verify_password,
    create_access_token,
    get_db,
    get_current_user,
    security,
    hash_token,
)
from pwdlib import PasswordHash


router = APIRouter(prefix="/auth", tags=["Authentication"])

password_hash = PasswordHash.recommended()


# USER REGISTRATION
@router.post("/register", status_code=status.HTTP_201_CREATED)
def register_user(user: UserRegister):
    db: Session = SessionLocal()

    try:
        normalized_email = str(user.email).strip().lower()

        existing_user = db.query(User).filter(
            func.lower(User.email) == normalized_email
        ).first()

        if existing_user:
            raise HTTPException(
                status_code=409,
                detail="Email is already registered",
            )

        hashed_password = password_hash.hash(user.password)

        new_user = User(
            full_name=user.full_name,
            email=normalized_email,
            hashed_password=hashed_password,
            role=user.role,
        )

        db.add(new_user)
        db.flush()

        # Create a patient profile in the same transaction.
        if user.role == "patient":
            new_profile = PatientProfile(
                user_id=new_user.id,
                full_name=new_user.full_name,
                email=new_user.email,
                age=user.age,
                gender=user.gender,
                contact_number=user.contact_number,
            )
            db.add(new_profile)

        db.commit()
        db.refresh(new_user)

        return {
            "message": "User registered successfully",
            "user": {
                "id": new_user.id,
                "full_name": new_user.full_name,
                "email": new_user.email,
                "role": new_user.role,
            },
        }

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Email is already registered or profile creation failed.",
        )

    except HTTPException:
        db.rollback()
        raise

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Registration could not be completed.",
        )

    finally:
        db.close()



# USER LOGIN
@router.post("/login")
def login_user(user: UserLogin):
    db: Session = SessionLocal()

    try:
        normalized_email = str(user.email).strip().lower()

        # Find all accounts matching the email, ignoring capitalization.
        matching_users = db.query(User).filter(
            func.lower(User.email) == normalized_email
        ).all()

        # Select the account whose password matches.
        existing_user = None

        for account in matching_users:
            if verify_password(
                user.password,
                account.hashed_password,
            ):
                existing_user = account
                break

        if not existing_user:
            raise HTTPException(
                status_code=401,
                detail="Invalid email or password",
            )

        if not existing_user.is_active:
            raise HTTPException(
                status_code=403,
                detail="This account is inactive.",
            )

        access_token = create_access_token(
            data={
                "sub": str(existing_user.id),
                "role": existing_user.role,
            }
        )

        return {
            "message": "Login successful",
            "access_token": access_token,
            "token_type": "bearer",
            "user": {
                "id": existing_user.id,
                "full_name": existing_user.full_name,
                "email": existing_user.email,
                "role": existing_user.role,
            },
        }

    finally:
        db.close()


# USER LOGOUT
@router.post("/logout")
def logout_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    token = credentials.credentials
    token_hash = hash_token(token)

    existing_revocation = db.query(RevokedToken).filter(
        RevokedToken.token_hash == token_hash
    ).first()

    if not existing_revocation:
        revoked_token = RevokedToken(token_hash=token_hash)
        db.add(revoked_token)
        db.commit()

    return {
        "message": "Logout successful"
    }
