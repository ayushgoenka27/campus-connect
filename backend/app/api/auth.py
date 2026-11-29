from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.dependencies import get_current_user_id, get_current_user as get_authenticated_user
from app.core.otp import generate_six_digit_otp, hash_otp, verify_otp_hash
from app.core.rate_limit import rate_limit
from app.core.security import (
    create_access_token,
    hash_password,
    verify_password,
)
from app.core.websocket import manager
from app.db.dependencies import get_db
from app.models.email_otp import EmailVerificationOTP
from app.models.user import User
from app.schemas.auth import (
    RegisterRequest,
    RegisterResponse,
    LoginRequest,
    TokenResponse,
    AuthMeResponse,
    ChangePasswordRequest,
    ChangePasswordResponse,
    VerifyOtpRequest,
    ResendOtpRequest,
    OtpActionResponse,
)
from app.services.email_service import send_verification_otp_email


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)


@router.post(
    "/register",
    response_model=RegisterResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(rate_limit(times=15, seconds=60, key="auth_register"))],
)
async def register(
    data: RegisterRequest,
    db: Session = Depends(get_db),
):
    # Authoritative institutional email domain check (FR-AUTH-1)
    norm_email = data.email.strip().lower()
    domain = norm_email.split("@")[-1]
    allowed = [d.lower() for d in settings.allowed_email_domains] if settings.allowed_email_domains else ["thapar.edu"]
    if domain not in allowed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Registration restricted to institutional domains: {', '.join(allowed)}",
        )

    norm_username = data.username.strip()
    existing_user = db.scalar(
        select(User).where(
            (User.email == norm_email)
            | (User.username == norm_username)
        )
    )

    if existing_user:
        # Refinement 1: Do not overwrite credentials or profile info for unverified accounts
        if not getattr(existing_user, "email_verified", True):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email or username is pending verification. Please verify your email or request a new code.",
            )
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email or username already exists",
        )

    # Refinement 3 & Production Security:
    # In production, email verification is unconditional and can NEVER be bypassed.
    should_auto_verify = False
    if settings.environment != "production" and getattr(settings, "auto_verify_email_on_register", False):
        should_auto_verify = True

    user = User(
        full_name=data.full_name.strip(),
        username=norm_username,
        email=norm_email,
        password_hash=hash_password(data.password),
        role="student",
        email_verified=should_auto_verify,
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    if not user.email_verified:
        # Invalidate any stale OTPs for safety
        db.execute(
            update(EmailVerificationOTP)
            .where(EmailVerificationOTP.user_id == user.id, EmailVerificationOTP.is_consumed == False)
            .values(is_consumed=True)
        )

        # Generate 6-digit OTP and store HMAC-SHA256 hash (Refinement 4)
        plain_otp = generate_six_digit_otp()
        otp_hash = hash_otp(plain_otp)
        now = datetime.utcnow()
        otp_record = EmailVerificationOTP(
            user_id=user.id,
            otp_hash=otp_hash,
            expires_at=now + timedelta(minutes=10),
            resend_available_at=now + timedelta(seconds=60),
            attempts=0,
            max_attempts=5,
            is_consumed=False,
        )
        db.add(otp_record)
        db.commit()

        # Dispatch email (Simulated in development console, SMTP in production)
        await send_verification_otp_email(
            to_email=user.email,
            otp=plain_otp,
            user_name=user.full_name,
        )

    return {
        "message": "User registered successfully",
        "user_id": user.id,
        "email": user.email,
        "verification_required": not user.email_verified,
    }


@router.post(
    "/verify-otp",
    response_model=OtpActionResponse,
    dependencies=[Depends(rate_limit(times=15, seconds=60, key="auth_verify_otp"))],
)
def verify_otp(
    data: VerifyOtpRequest,
    db: Session = Depends(get_db),
):
    user = db.scalar(select(User).where(User.email == data.email))
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Account not found. Please register first.",
        )

    if getattr(user, "email_verified", False):
        return {
            "message": "Email is already verified. You can sign in.",
            "cooldown_seconds": 0,
            "email": user.email,
        }

    otp_record = db.scalar(
        select(EmailVerificationOTP)
        .where(
            EmailVerificationOTP.user_id == user.id,
            EmailVerificationOTP.is_consumed == False,
        )
        .order_by(EmailVerificationOTP.created_at.desc())
        .with_for_update()
    )

    if not otp_record:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No active verification code found. Please request a new code.",
        )

    now = datetime.utcnow()

    # Check expiry
    if now > otp_record.expires_at:
        otp_record.is_consumed = True
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Verification code has expired. Please request a new code.",
        )

    # Check attempt threshold (Refinement 2: max 5 failed attempts per OTP)
    if otp_record.attempts >= otp_record.max_attempts:
        otp_record.is_consumed = True
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Maximum verification attempts exceeded. Please request a new code.",
        )

    # Verify HMAC hash
    if not verify_otp_hash(data.otp, otp_record.otp_hash):
        otp_record.attempts += 1
        remaining = max(0, otp_record.max_attempts - otp_record.attempts)
        if remaining == 0:
            otp_record.is_consumed = True
        db.commit()

        if remaining == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid verification code. Maximum attempts reached. Please request a new code.",
            )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid verification code. {remaining} attempt{'s' if remaining != 1 else ''} remaining.",
        )

    # Success: consume OTP and activate user
    otp_record.is_consumed = True
    user.email_verified = True
    db.commit()

    return {
        "message": "Email verified successfully! You can now sign in.",
        "cooldown_seconds": 0,
        "email": user.email,
    }


@router.post(
    "/resend-otp",
    response_model=OtpActionResponse,
    dependencies=[Depends(rate_limit(times=10, seconds=60, key="auth_resend_otp"))],
)
async def resend_otp(
    data: ResendOtpRequest,
    db: Session = Depends(get_db),
):
    user = db.scalar(select(User).where(User.email == data.email))
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Account not found. Please register first.",
        )

    if getattr(user, "email_verified", False):
        return {
            "message": "Email is already verified. You can sign in.",
            "cooldown_seconds": 0,
            "email": user.email,
        }

    now = datetime.utcnow()

    # Refinement 2: Rolling hourly throttling (max 5 OTP generations per hour)
    one_hour_ago = now - timedelta(hours=1)
    recent_count = db.scalar(
        select(func.count(EmailVerificationOTP.id))
        .where(
            EmailVerificationOTP.user_id == user.id,
            EmailVerificationOTP.created_at >= one_hour_ago,
        )
    ) or 0

    if recent_count >= 5:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many verification requests. Please try again after 1 hour.",
        )

    latest_otp = db.scalar(
        select(EmailVerificationOTP)
        .where(EmailVerificationOTP.user_id == user.id)
        .order_by(EmailVerificationOTP.created_at.desc())
        .with_for_update()
    )

    # Refinement 2: 60-second cooldown
    if latest_otp and now < latest_otp.resend_available_at:
        remaining_cooldown = int((latest_otp.resend_available_at - now).total_seconds()) + 1
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Please wait {remaining_cooldown} seconds before requesting a new code.",
        )

    # Invalidate previous unconsumed OTPs
    db.execute(
        update(EmailVerificationOTP)
        .where(EmailVerificationOTP.user_id == user.id, EmailVerificationOTP.is_consumed == False)
        .values(is_consumed=True)
    )

    # Generate fresh OTP
    plain_otp = generate_six_digit_otp()
    otp_hash = hash_otp(plain_otp)
    new_otp = EmailVerificationOTP(
        user_id=user.id,
        otp_hash=otp_hash,
        expires_at=now + timedelta(minutes=10),
        resend_available_at=now + timedelta(seconds=60),
        attempts=0,
        max_attempts=5,
        is_consumed=False,
    )
    db.add(new_otp)
    db.commit()

    await send_verification_otp_email(
        to_email=user.email,
        otp=plain_otp,
        user_name=user.full_name,
    )

    return {
        "message": "A new verification code has been sent to your email.",
        "cooldown_seconds": 60,
        "email": user.email,
    }


@router.post(
    "/login",
    response_model=TokenResponse,
    dependencies=[Depends(rate_limit(times=15, seconds=60, key="auth_login"))],
)
def login(
    data: LoginRequest,
    db: Session = Depends(get_db),
):
    user = db.scalar(
        select(User).where(User.email == data.email)
    )

    if not user or not verify_password(
        data.password,
        user.password_hash,
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive",
        )

    # Require email verification before allowing login
    if not getattr(user, "email_verified", True):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Email verification required. Please verify your email to activate your account.",
        )

    access_token = create_access_token(
        user.id,
        token_version=getattr(user, "token_version", 1),
    )

    return {
        "access_token": access_token,
        "token_type": "bearer",
    }


@router.post(
    "/change-password",
    response_model=ChangePasswordResponse,
    dependencies=[Depends(rate_limit(times=10, seconds=60, key="auth_change_password"))],
)
async def change_password(
    data: ChangePasswordRequest,
    current_user: User = Depends(get_authenticated_user),
    db: Session = Depends(get_db),
):
    """
    Secure password change endpoint (FR-SET-1).
    Validates current password, updates to Argon2 hash, increments token_version to
    invalidate all previous sessions/tokens, and terminates active WebSockets.
    """
    if not verify_password(data.current_password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect",
        )

    if verify_password(data.new_password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="New password must be different from current password",
        )

    # Invalidate all existing sessions by incrementing token_version
    current_user.password_hash = hash_password(data.new_password)
    current_user.token_version = getattr(current_user, "token_version", 1) + 1
    db.commit()
    db.refresh(current_user)

    # Disconnect any open WebSocket connections immediately
    await manager.disconnect_user(current_user.id, code=1008)

    # Issue fresh token for the current session reflecting the new token_version
    new_token = create_access_token(
        user_id=current_user.id,
        token_version=current_user.token_version,
    )

    return {
        "message": "Password changed successfully",
        "access_token": new_token,
        "token_type": "bearer",
    }


@router.post(
    "/logout",
    status_code=status.HTTP_200_OK,
)
async def logout(
    current_user: User = Depends(get_authenticated_user),
    db: Session = Depends(get_db),
):
    """
    Genuine server-side JWT revocation (FR-AUTH-5, TD-024).
    Increments token_version in PostgreSQL, invalidating the current
    access token (and any other sessions using this token_version) for both
    REST endpoints and WebSocket connections, and closes all active WebSockets.
    """
    current_user.token_version = getattr(current_user, "token_version", 1) + 1
    db.commit()
    db.refresh(current_user)

    await manager.disconnect_user(current_user.id, code=1008)

    return {
        "message": "Logged out successfully; session invalidated",
    }


@router.get(
    "/me",
    response_model=AuthMeResponse,
)
def get_current_user_profile(
    current_user: User = Depends(get_authenticated_user),
):
    return {
        "id": current_user.id,
        "full_name": current_user.full_name,
        "username": current_user.username,
        "email": current_user.email,
        "role": current_user.role,
    }