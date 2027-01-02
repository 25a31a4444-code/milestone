from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.automation.jobs import refresh_career_recommendations
from app.core.config import get_settings
from app.core.rate_limit import check_rate_limit, get_client_ip
from app.core.security import (
    create_access_token,
    generate_one_time_token,
    hash_one_time_token,
    hash_password,
    validate_password_strength,
    verify_password,
)
from app.db.models import (
    AuthToken,
    CareerPreference,
    NotificationPreference,
    StudentProfile,
    User,
)
from app.db.session import get_db
from app.services.email_service import get_email_status, send_email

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


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str = Field(min_length=16, max_length=256)
    new_password: str = Field(min_length=8, max_length=128)


class VerifyEmailRequest(BaseModel):
    token: str = Field(min_length=16, max_length=256)


class DeleteAccountRequest(BaseModel):
    confirm: str


def _user_summary(user: User) -> dict:
    effective_role = "student" if user.is_demo else (user.role or "student")
    return {
        "id": user.id,
        "full_name": user.full_name,
        "email": user.email,
        "is_demo": user.is_demo,
        "role": effective_role,
        "email_verified": bool(user.email_verified),
        "degree": user.profile.degree if user.profile else None,
        "department": user.profile.department if user.profile else None,
        "college": user.profile.college if user.profile else None,
        "current_year": user.profile.current_year if user.profile else None,
        "cgpa": user.profile.cgpa if user.profile else None,
        "cgpa_scale": user.profile.cgpa_scale if user.profile else 10.0,
        "target_role": user.career_preference.target_role if user.career_preference else None,
    }


def _as_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _issue_auth_token(db: Session, user: User, purpose: str, expire_minutes: int) -> str:
    now = datetime.now(timezone.utc)
    # Invalidate any earlier unused tokens for the same user & purpose
    (
        db.query(AuthToken)
        .filter(
            AuthToken.user_id == user.id,
            AuthToken.purpose == purpose,
            AuthToken.used_at.is_(None),
        )
        .update({"used_at": now})
    )
    raw, token_hash = generate_one_time_token()
    db.add(
        AuthToken(
            user_id=user.id,
            token_hash=token_hash,
            purpose=purpose,
            expires_at=now + timedelta(minutes=expire_minutes),
        )
    )
    db.commit()
    return raw


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, request: Request, db: Session = Depends(get_db)):
    check_rate_limit("auth_register", get_client_ip(request), max_requests=5, window_seconds=60)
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
        role="student",
        email_verified=False,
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

    # Optionally send email verification token if an email provider is configured (never blocks signup)
    settings = get_settings()
    if get_email_status()["configured"]:
        raw_token = _issue_auth_token(
            db, user, "email_verify", settings.EMAIL_VERIFY_TOKEN_EXPIRE_MINUTES
        )
        verify_url = f"{settings.FRONTEND_URL.rstrip('/')}/verify-email?token={raw_token}"
        send_email(
            to_email=user.email,
            subject="Verify your MILESTONE email address",
            text_body=(
                f"Hi {user.full_name},\n\n"
                f"Please verify your email address for MILESTONE:\n{verify_url}\n\n"
                f"This link expires in {settings.EMAIL_VERIFY_TOKEN_EXPIRE_MINUTES // 60} hours and can only be used once."
            ),
        )

    refresh_career_recommendations(db, user, trigger="event")
    token = create_access_token(str(user.id), {"email": user.email, "role": user.role})
    return {"access_token": token, "token_type": "bearer", "user": _user_summary(user)}


@router.post("/login")
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    check_rate_limit("auth_login", get_client_ip(request), max_requests=10, window_seconds=60)
    email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="This account is inactive.")

    # Never lock out existing unverified accounts on login.
    user.last_login_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(user)

    effective_role = "student" if user.is_demo else (user.role or "student")
    token = create_access_token(str(user.id), {"email": user.email, "role": effective_role})
    return {"access_token": token, "token_type": "bearer", "user": _user_summary(user)}


@router.post("/demo")
def login_demo(request: Request, db: Session = Depends(get_db)):
    """Sign into the explicitly labelled Demo Student Account (never an admin)."""
    check_rate_limit("auth_demo", get_client_ip(request), max_requests=10, window_seconds=60)
    from app.db.seed_demo import ensure_demo_user

    user = ensure_demo_user(db)
    user.last_login_at = datetime.now(timezone.utc)
    if user.role != "student":
        user.role = "student"
    db.commit()
    db.refresh(user)
    token = create_access_token(str(user.id), {"email": user.email, "is_demo": True, "role": "student"})
    return {"access_token": token, "token_type": "bearer", "user": _user_summary(user)}


@router.post("/forgot-password")
def forgot_password(
    payload: ForgotPasswordRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    check_rate_limit("auth_forgot_password", get_client_ip(request), max_requests=5, window_seconds=60)
    settings = get_settings()
    email_state = get_email_status()
    email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email, User.is_active.is_(True)).first()

    if user and not user.is_demo:
        raw_token = _issue_auth_token(
            db, user, "password_reset", settings.PASSWORD_RESET_TOKEN_EXPIRE_MINUTES
        )
        reset_url = f"{settings.FRONTEND_URL.rstrip('/')}/reset-password?token={raw_token}"
        if email_state["configured"]:
            send_email(
                to_email=user.email,
                subject="Reset your MILESTONE password",
                text_body=(
                    f"Hi {user.full_name},\n\n"
                    f"Use this single-use link to reset your password:\n{reset_url}\n\n"
                    f"This link expires in {settings.PASSWORD_RESET_TOKEN_EXPIRE_MINUTES} minutes. "
                    "If you did not request this, you can safely ignore this email."
                ),
            )

    # Generic response prevents email enumeration and never leaks raw tokens.
    msg = (
        "If an account exists for that email, a password reset link has been sent."
        if email_state["configured"]
        else "Password reset email delivery is not configured on this server yet. Contact the administrator to configure EMAIL_PROVIDER."
    )
    return {"status": "ok", "email_configured": email_state["configured"], "message": msg}


@router.post("/reset-password")
def reset_password(
    payload: ResetPasswordRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    check_rate_limit("auth_reset_password", get_client_ip(request), max_requests=10, window_seconds=60)
    strength_error = validate_password_strength(payload.new_password)
    if strength_error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=strength_error)

    token_hash = hash_one_time_token(payload.token.strip())
    rec = (
        db.query(AuthToken)
        .filter(AuthToken.token_hash == token_hash, AuthToken.purpose == "password_reset")
        .first()
    )
    now = datetime.now(timezone.utc)
    if not rec or rec.used_at is not None or _as_utc(rec.expires_at) <= now:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This password reset link is invalid, expired, or has already been used.",
        )

    user = db.query(User).filter(User.id == rec.user_id, User.is_active.is_(True)).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Account not found.")
    if user.is_demo:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="The shared demo account password cannot be changed.",
        )

    user.password_hash = hash_password(payload.new_password)
    rec.used_at = now
    db.add(user)
    db.add(rec)
    db.commit()
    return {"status": "ok", "message": "Password updated successfully. You can now sign in."}


@router.post("/send-verification")
def send_verification_email(
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    check_rate_limit("auth_send_verify", f"{user.id}:{get_client_ip(request)}", max_requests=5, window_seconds=60)
    if user.is_demo:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Email verification is disabled for the shared demo account.",
        )
    if user.email_verified:
        return {"status": "already_verified", "sent": False, "message": "Your email is already verified."}

    email_state = get_email_status()
    if not email_state["configured"]:
        return {
            "status": "not_configured",
            "sent": False,
            "message": "Email delivery is not configured on this server (EMAIL_PROVIDER=none).",
        }

    settings = get_settings()
    raw_token = _issue_auth_token(
        db, user, "email_verify", settings.EMAIL_VERIFY_TOKEN_EXPIRE_MINUTES
    )
    verify_url = f"{settings.FRONTEND_URL.rstrip('/')}/verify-email?token={raw_token}"
    result = send_email(
        to_email=user.email,
        subject="Verify your MILESTONE email address",
        text_body=(
            f"Hi {user.full_name},\n\n"
            f"Click the single-use link below to verify your email address:\n{verify_url}\n\n"
            f"This link expires in {settings.EMAIL_VERIFY_TOKEN_EXPIRE_MINUTES // 60} hours."
        ),
    )
    if not result["sent"]:
        return {
            "status": "failed",
            "sent": False,
            "message": "Could not send verification email. Please try again later.",
        }
    return {"status": "sent", "sent": True, "message": f"Verification link sent to {user.email}."}


@router.post("/verify-email")
def verify_email(
    payload: VerifyEmailRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    check_rate_limit("auth_verify_email", get_client_ip(request), max_requests=10, window_seconds=60)
    token_hash = hash_one_time_token(payload.token.strip())
    rec = (
        db.query(AuthToken)
        .filter(AuthToken.token_hash == token_hash, AuthToken.purpose == "email_verify")
        .first()
    )
    now = datetime.now(timezone.utc)
    if not rec or rec.used_at is not None or _as_utc(rec.expires_at) <= now:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This verification link is invalid, expired, or has already been used.",
        )

    user = db.query(User).filter(User.id == rec.user_id, User.is_active.is_(True)).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Account not found.")

    user.email_verified = True
    user.email_verified_at = now
    rec.used_at = now
    db.add(user)
    db.add(rec)
    db.commit()
    return {"status": "verified", "message": "Email verified successfully."}


@router.get("/me")
def get_me(user: User = Depends(get_current_user)):
    return _user_summary(user)


@router.delete("/me")
def delete_account(
    payload: DeleteAccountRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if user.is_demo:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="The shared demo account cannot be deleted.",
        )
    if (payload.confirm or "").strip().upper() != "DELETE":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please confirm deletion by sending confirm='DELETE'.",
        )

    # All child records cascade via FK ON DELETE CASCADE and ORM delete-orphan relationships.
    db.delete(user)
    db.commit()
    return {"status": "deleted", "message": "Your account and all associated data have been permanently deleted."}


@router.post("/logout")
def logout():
    # Stateless JWT logout; client clears token. Endpoint provided for explicit session lifecycle.
    return {"status": "ok", "message": "Signed out successfully."}
