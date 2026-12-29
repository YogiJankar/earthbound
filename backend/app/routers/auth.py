"""Authentication router: register, login, logout, verify email, forgot/reset password, delete account."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import (
    create_access_token,
    enforce_auth_rate_limit,
    generate_opaque_token,
    get_current_user,
    hash_password,
    hash_token,
    verify_password,
)
from app.db.database import get_db
from app.db.models import (
    Achievement,
    AuditLog,
    AuthToken,
    PlayerStatistics,
    User,
    UserAchievement,
    UserPreference,
    UserProfile,
)
from app.schemas.api import (
    AuthResponse,
    DeleteAccountRequest,
    ForgotPasswordRequest,
    LoginRequest,
    RegisterRequest,
    ResetPasswordRequest,
    UserOut,
    VerifyEmailRequest,
)

router = APIRouter(prefix="/auth", tags=["auth"])


def _serialize_user(user: User) -> UserOut:
    return UserOut(
        id=user.id,
        email=user.email,
        role=user.role,
        email_verified=user.email_verified,
        privacy_consent_at=user.privacy_consent_at,
        created_at=user.created_at,
        profile=user.profile,
        preferences=user.preferences,
        stats=user.stats,
    )


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(
    payload: RegisterRequest,
    db: Session = Depends(get_db),
    _rl: None = Depends(enforce_auth_rate_limit),
):
    if not payload.privacy_consent:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Privacy consent is required to create an EARTHBOUND account.",
        )

    email_norm = payload.email.strip().lower()
    username_norm = payload.username.strip()

    if db.query(User).filter(User.email == email_norm).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account with this email already exists.")
    if db.query(UserProfile).filter(UserProfile.username == username_norm).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This username is already taken.")

    now = datetime.now(timezone.utc)
    user = User(
        email=email_norm,
        password_hash=hash_password(payload.password),
        role="player",
        email_verified=False,
        privacy_consent_at=now,
        privacy_version="1.0",
    )
    db.add(user)
    db.flush()

    db.add(
        UserProfile(
            user_id=user.id,
            username=username_norm,
            display_name=username_norm,
            avatar_key=payload.avatar_key,
            preferred_language=payload.preferred_language,
            city_name=payload.city_name.strip() or "Mumbai",
            interests=payload.interests,
            profile_visibility="public",
            location_sharing_opt_in=False,
        )
    )
    db.add(UserPreference(user_id=user.id))
    db.add(PlayerStatistics(user_id=user.id, level=1, total_xp=0))

    # Create real email verification token stored hashed in DB
    raw_verify_token = generate_opaque_token(24)
    db.add(
        AuthToken(
            user_id=user.id,
            token_hash=hash_token(raw_verify_token),
            token_type="email_verify",
            expires_at=now + timedelta(hours=24),
        )
    )
    db.add(
        AuditLog(
            actor_user_id=user.id,
            action="user.registered",
            resource_type="user",
            resource_id=user.id,
            metadata_json={"city": payload.city_name},
        )
    )
    db.commit()
    db.refresh(user)

    settings = get_settings()
    token = create_access_token(user.id, user.role, user.email)
    return AuthResponse(
        access_token=token,
        user=_serialize_user(user),
        # In dev mode (no SMTP configured), return verification token so tester can verify end-to-end
        dev_verification_token=raw_verify_token if settings.is_dev and not settings.smtp_host else None,
    )


@router.post("/login", response_model=AuthResponse)
def login(
    payload: LoginRequest,
    db: Session = Depends(get_db),
    _rl: None = Depends(enforce_auth_rate_limit),
):
    email_norm = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email_norm, User.deleted_at.is_(None)).first()
    if not user or not user.is_active or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    db.add(AuditLog(actor_user_id=user.id, action="user.login", resource_type="user", resource_id=user.id))
    db.commit()
    db.refresh(user)

    token = create_access_token(user.id, user.role, user.email)
    return AuthResponse(access_token=token, user=_serialize_user(user))


@router.post("/logout", status_code=status.HTTP_200_OK)
def logout(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.add(AuditLog(actor_user_id=user.id, action="user.logout", resource_type="user", resource_id=user.id))
    db.commit()
    return {"message": "Signed out successfully."}


@router.get("/me", response_model=UserOut)
def get_me(user: User = Depends(get_current_user)):
    return _serialize_user(user)


@router.post("/verify-email")
def verify_email(payload: VerifyEmailRequest, db: Session = Depends(get_db)):
    now = datetime.now(timezone.utc)
    t_hash = hash_token(payload.token)
    record = (
        db.query(AuthToken)
        .filter(
            AuthToken.token_hash == t_hash,
            AuthToken.token_type == "email_verify",
            AuthToken.consumed_at.is_(None),
        )
        .first()
    )
    if not record or record.expires_at.replace(tzinfo=timezone.utc) < now:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Verification token is invalid or expired.")

    user = db.query(User).filter(User.id == record.user_id, User.deleted_at.is_(None)).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Account not found.")

    user.email_verified = True
    record.consumed_at = now

    # Unlock 'First Signal' onboarding achievement (real DB unlock!)
    first_signal = db.query(Achievement).filter(Achievement.slug == "first-signal").first()
    if first_signal:
        existing = (
            db.query(UserAchievement)
            .filter(UserAchievement.user_id == user.id, UserAchievement.achievement_id == first_signal.id)
            .first()
        )
        if not existing:
            from app.services.game_engine import award_xp
            db.add(UserAchievement(user_id=user.id, achievement_id=first_signal.id))
            award_xp(db, user, first_signal.xp_bonus, "Achievement unlocked: First Signal", "achievement", first_signal.id)

    db.add(AuditLog(actor_user_id=user.id, action="user.email_verified", resource_type="user", resource_id=user.id))
    db.commit()
    return {"message": "Email verified! 'First Signal' achievement unlocked.", "email_verified": True}


@router.post("/forgot-password")
def forgot_password(
    payload: ForgotPasswordRequest,
    db: Session = Depends(get_db),
    _rl: None = Depends(enforce_auth_rate_limit),
):
    settings = get_settings()
    email_norm = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email_norm, User.deleted_at.is_(None)).first()
    dev_token = None

    if user:
        now = datetime.now(timezone.utc)
        raw_reset = generate_opaque_token(24)
        db.add(
            AuthToken(
                user_id=user.id,
                token_hash=hash_token(raw_reset),
                token_type="password_reset",
                expires_at=now + timedelta(minutes=30),
            )
        )
        db.add(AuditLog(actor_user_id=user.id, action="user.password_reset_requested", resource_type="user", resource_id=user.id))
        db.commit()
        if settings.is_dev and not settings.smtp_host:
            dev_token = raw_reset

    # Always return neutral response to prevent account enumeration
    resp = {"message": "If an account exists for that email, password reset instructions have been issued."}
    if dev_token:
        resp["dev_reset_token"] = dev_token
    return resp


@router.post("/reset-password")
def reset_password(
    payload: ResetPasswordRequest,
    db: Session = Depends(get_db),
    _rl: None = Depends(enforce_auth_rate_limit),
):
    now = datetime.now(timezone.utc)
    t_hash = hash_token(payload.token)
    record = (
        db.query(AuthToken)
        .filter(
            AuthToken.token_hash == t_hash,
            AuthToken.token_type == "password_reset",
            AuthToken.consumed_at.is_(None),
        )
        .first()
    )
    if not record or record.expires_at.replace(tzinfo=timezone.utc) < now:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Reset token is invalid or expired.")

    user = db.query(User).filter(User.id == record.user_id, User.deleted_at.is_(None)).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Account not found.")

    user.password_hash = hash_password(payload.new_password)
    record.consumed_at = now
    db.add(AuditLog(actor_user_id=user.id, action="user.password_reset_completed", resource_type="user", resource_id=user.id))
    db.commit()
    return {"message": "Password updated successfully. You may now sign in."}


@router.delete("/me", status_code=status.HTTP_200_OK)
def delete_account(
    payload: DeleteAccountRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.confirm_text.strip().upper() != "DELETE":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Please type DELETE to confirm account deletion.")
    if payload.password and not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Password verification failed.")

    db.add(
        AuditLog(
            actor_user_id=None,
            action="user.account_deleted",
            resource_type="user",
            resource_id=user.id,
            metadata_json={"reason": "user_requested"},
        )
    )
    db.delete(user)
    db.commit()
    return {"message": "Your account and personal data have been permanently deleted."}
