from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.automation.jobs import refresh_career_recommendations
from app.core.security import (
    create_access_token,
    hash_password,
    validate_password_strength,
    verify_password,
)
from app.db.models import CareerPreference, NotificationPreference, StudentProfile, User
from app.db.session import get_db

router = APIRouter(prefix="/auth", tags=["Authentication"])


class RegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=150)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    college: str | None = None
    degree: str | None = None
    department: str | None = None
    current_year: int | None = Field(default=None, ge=1, le=6)
    target_role: str | None = None


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


def _user_summary(user: User) -> dict:
    return {
        "id": user.id,
        "full_name": user.full_name,
        "email": user.email,
        "is_demo": user.is_demo,
        "degree": user.profile.degree if user.profile else None,
        "department": user.profile.department if user.profile else None,
        "college": user.profile.college if user.profile else None,
        "current_year": user.profile.current_year if user.profile else None,
        "cgpa": user.profile.cgpa if user.profile else None,
        "cgpa_scale": user.profile.cgpa_scale if user.profile else 10.0,
        "target_role": user.career_preference.target_role if user.career_preference else None,
    }


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    strength_error = validate_password_strength(payload.password)
    if strength_error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=strength_error)

    user = User(
        email=email,
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        last_login_at=datetime.now(timezone.utc),
    )
    db.add(user)
    db.flush()

    db.add(
        StudentProfile(
            user_id=user.id,
            college=payload.college,
            degree=payload.degree,
            department=payload.department,
            current_year=payload.current_year,
        )
    )
    db.add(CareerPreference(user_id=user.id, target_role=payload.target_role))
    db.add(NotificationPreference(user_id=user.id))
    db.commit()
    db.refresh(user)

    refresh_career_recommendations(db, user, trigger="event")
    token = create_access_token(str(user.id), {"email": user.email})
    return {"access_token": token, "token_type": "bearer", "user": _user_summary(user)}


@router.post("/login")
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="This account is inactive.")

    user.last_login_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(user)

    token = create_access_token(str(user.id), {"email": user.email})
    return {"access_token": token, "token_type": "bearer", "user": _user_summary(user)}


@router.post("/demo")
def login_demo(db: Session = Depends(get_db)):
    """Sign into the explicitly labelled Demo Student Account for live presentations."""
    from app.db.seed_demo import ensure_demo_user

    user = ensure_demo_user(db)
    user.last_login_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(user)
    token = create_access_token(str(user.id), {"email": user.email, "is_demo": True})
    return {"access_token": token, "token_type": "bearer", "user": _user_summary(user)}


@router.get("/me")
def get_me(user: User = Depends(get_current_user)):
    return _user_summary(user)


@router.post("/logout")
def logout():
    # Stateless JWT logout; client clears token. Endpoint provided for explicit session lifecycle.
    return {"status": "ok", "message": "Signed out successfully."}
