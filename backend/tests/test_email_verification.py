from datetime import datetime, timedelta
import pytest
from sqlalchemy import select

from app.core.config import settings
from app.core.otp import generate_six_digit_otp, hash_otp, verify_otp_hash
from app.core.security import hash_password
from app.models.email_otp import EmailVerificationOTP
from app.models.user import User


@pytest.fixture(autouse=True)
def enforce_email_verification():
    """Ensure email verification is strictly required during email verification tests."""
    original = getattr(settings, "auto_verify_email_on_register", False)
    settings.auto_verify_email_on_register = False
    yield
    settings.auto_verify_email_on_register = original


def test_registration_creates_unverified_student_and_hashed_otp(client, db_session):
    """
    FR-AUTH-1, SEC-EMAIL-OTP:
    Registration creates user with email_verified=False and inserts an HMAC-hashed OTP record.
    Plaintext OTP must not be exposed in the response.
    """
    response = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Test Student",
            "username": "test_student_otp",
            "email": "test_student_otp@thapar.edu",
            "password": "SecurePassword123!",
        },
    )

    assert response.status_code == 201
    data = response.json()
    assert data["verification_required"] is True
    assert "otp" not in data  # Plaintext OTP never exposed in response

    # Check user state in DB
    user = db_session.scalar(select(User).where(User.username == "test_student_otp"))
    assert user is not None
    assert user.email_verified is False
    assert user.role == "student"

    # Check OTP record in DB
    otp_record = db_session.scalar(
        select(EmailVerificationOTP).where(EmailVerificationOTP.user_id == user.id)
    )
    assert otp_record is not None
    assert len(otp_record.otp_hash) == 64  # SHA256 hex digest
    assert otp_record.is_consumed is False
    assert otp_record.attempts == 0
    assert otp_record.max_attempts == 5


def test_unverified_student_cannot_login(client, db_session):
    """
    Unverified accounts must be rejected at login with 403 Forbidden.
    """
    user = User(
        full_name="Unverified User",
        username="unverified_login",
        email="unverified_login@thapar.edu",
        password_hash=hash_password("Password123!"),
        role="student",
        email_verified=False,
    )
    db_session.add(user)
    db_session.commit()

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "unverified_login@thapar.edu",
            "password": "Password123!",
        },
    )

    assert response.status_code == 403
    assert "Email verification required" in response.json()["detail"]


def test_refinement_1_protect_unverified_accounts_on_reregistration(client, db_session):
    """
    Refinement 1: Repeated registration for an existing unverified account must reject with 409
    and must NOT overwrite existing credentials, username, or profile data.
    """
    original_pass_hash = hash_password("OriginalPassword123!")
    user = User(
        full_name="Original Name",
        username="original_unverified",
        email="original_unverified@thapar.edu",
        password_hash=original_pass_hash,
        role="student",
        email_verified=False,
    )
    db_session.add(user)
    db_session.commit()

    # Attacker tries to overwrite the account with new details
    response = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Attacker Hijack",
            "username": "original_unverified",
            "email": "original_unverified@thapar.edu",
            "password": "AttackerPassword999!",
        },
    )

    assert response.status_code == 409
    assert "pending verification" in response.json()["detail"].lower()

    # Verify original details remain untouched
    db_session.refresh(user)
    assert user.full_name == "Original Name"
    assert user.password_hash == original_pass_hash


def test_verify_otp_success_activates_user_and_enables_login(client, db_session):
    """
    Submitting the correct OTP verifies the account, consumes the OTP, and enables login.
    """
    user = User(
        full_name="Verify Me",
        username="verify_me_user",
        email="verify_me@thapar.edu",
        password_hash=hash_password("VerifyPassword123!"),
        role="student",
        email_verified=False,
    )
    db_session.add(user)
    db_session.commit()

    plain_otp = "123456"
    now = datetime.utcnow()
    otp_record = EmailVerificationOTP(
        user_id=user.id,
        otp_hash=hash_otp(plain_otp),
        expires_at=now + timedelta(minutes=10),
        resend_available_at=now + timedelta(seconds=60),
        attempts=0,
        max_attempts=5,
        is_consumed=False,
    )
    db_session.add(otp_record)
    db_session.commit()

    # Verify with valid code
    response = client.post(
        "/api/v1/auth/verify-otp",
        json={
            "email": "verify_me@thapar.edu",
            "otp": plain_otp,
        },
    )

    assert response.status_code == 200
    assert "Email verified successfully" in response.json()["message"]

    db_session.refresh(user)
    db_session.refresh(otp_record)
    assert user.email_verified is True
    assert otp_record.is_consumed is True

    # Login now succeeds
    login_resp = client.post(
        "/api/v1/auth/login",
        json={
            "email": "verify_me@thapar.edu",
            "password": "VerifyPassword123!",
        },
    )
    assert login_resp.status_code == 200
    assert "access_token" in login_resp.json()


def test_verify_otp_invalid_code_decrements_attempts(client, db_session):
    """
    Submitting invalid code increments attempts and shows remaining tries.
    After max attempts (5), OTP is consumed and rejected.
    """
    user = User(
        full_name="Attempts User",
        username="attempts_user",
        email="attempts_user@thapar.edu",
        password_hash=hash_password("Password123!"),
        role="student",
        email_verified=False,
    )
    db_session.add(user)
    db_session.commit()

    plain_otp = "654321"
    now = datetime.utcnow()
    otp_record = EmailVerificationOTP(
        user_id=user.id,
        otp_hash=hash_otp(plain_otp),
        expires_at=now + timedelta(minutes=10),
        resend_available_at=now + timedelta(seconds=60),
        attempts=0,
        max_attempts=5,
        is_consumed=False,
    )
    db_session.add(otp_record)
    db_session.commit()

    # First invalid attempt (4 attempts remaining)
    resp1 = client.post(
        "/api/v1/auth/verify-otp",
        json={"email": "attempts_user@thapar.edu", "otp": "000000"},
    )
    assert resp1.status_code == 400
    assert "4 attempts remaining" in resp1.json()["detail"]

    # Repeat 4 more invalid attempts to exhaust all 5
    for _ in range(3):
        client.post(
            "/api/v1/auth/verify-otp",
            json={"email": "attempts_user@thapar.edu", "otp": "000000"},
        )

    # 5th attempt exhausts limit
    resp5 = client.post(
        "/api/v1/auth/verify-otp",
        json={"email": "attempts_user@thapar.edu", "otp": "000000"},
    )
    assert resp5.status_code == 400
    assert "Maximum attempts reached" in resp5.json()["detail"]

    db_session.refresh(otp_record)
    assert otp_record.is_consumed is True


def test_verify_otp_expired_code_is_rejected(client, db_session):
    """
    Expired OTP codes are rejected and consumed.
    """
    user = User(
        full_name="Expired User",
        username="expired_user",
        email="expired_user@thapar.edu",
        password_hash=hash_password("Password123!"),
        role="student",
        email_verified=False,
    )
    db_session.add(user)
    db_session.commit()

    plain_otp = "112233"
    past = datetime.utcnow() - timedelta(minutes=5)
    otp_record = EmailVerificationOTP(
        user_id=user.id,
        otp_hash=hash_otp(plain_otp),
        expires_at=past,
        resend_available_at=past,
        attempts=0,
        max_attempts=5,
        is_consumed=False,
    )
    db_session.add(otp_record)
    db_session.commit()

    response = client.post(
        "/api/v1/auth/verify-otp",
        json={"email": "expired_user@thapar.edu", "otp": plain_otp},
    )
    assert response.status_code == 400
    assert "expired" in response.json()["detail"].lower()


def test_refinement_2_resend_cooldown_and_hourly_throttling(client, db_session):
    """
    Refinement 2:
    - 60-second cooldown is enforced between resends.
    - Rolling hourly limit (max 5 resends/hr) blocks abuse.
    """
    user = User(
        full_name="Resend User",
        username="resend_user",
        email="resend_user@thapar.edu",
        password_hash=hash_password("Password123!"),
        role="student",
        email_verified=False,
    )
    db_session.add(user)
    db_session.commit()

    now = datetime.utcnow()
    # Active cooldown
    otp_record = EmailVerificationOTP(
        user_id=user.id,
        otp_hash=hash_otp("111111"),
        expires_at=now + timedelta(minutes=10),
        resend_available_at=now + timedelta(seconds=45),
        attempts=0,
        max_attempts=5,
        is_consumed=False,
    )
    db_session.add(otp_record)
    db_session.commit()

    # Resend during cooldown -> 429
    resp_cooldown = client.post(
        "/api/v1/auth/resend-otp",
        json={"email": "resend_user@thapar.edu"},
    )
    assert resp_cooldown.status_code == 429
    assert "Please wait" in resp_cooldown.json()["detail"]

    # Fast-forward cooldown to past
    otp_record.resend_available_at = now - timedelta(seconds=1)
    db_session.commit()

    # Resend now succeeds
    resp_success = client.post(
        "/api/v1/auth/resend-otp",
        json={"email": "resend_user@thapar.edu"},
    )
    assert resp_success.status_code == 200
    assert resp_success.json()["cooldown_seconds"] == 60

    # Test hourly throttling: add 4 more OTPs in the current hour (total 5)
    for i in range(4):
        db_session.add(
            EmailVerificationOTP(
                user_id=user.id,
                otp_hash=hash_otp(f"22222{i}"),
                expires_at=now + timedelta(minutes=10),
                resend_available_at=now - timedelta(seconds=10),
                attempts=0,
                max_attempts=5,
                is_consumed=True,
                created_at=now - timedelta(minutes=5),
            )
        )
    db_session.commit()

    # 6th attempt in the hour should trigger hourly rate limit 429
    resp_hourly = client.post(
        "/api/v1/auth/resend-otp",
        json={"email": "resend_user@thapar.edu"},
    )
    assert resp_hourly.status_code == 429
    assert "Too many verification requests" in resp_hourly.json()["detail"]


def test_existing_verified_users_login_normally(client, db_session):
    """
    Existing users with email_verified=True can authenticate normally.
    """
    user = User(
        full_name="Existing Verified Student",
        username="existing_student",
        email="existing_student@thapar.edu",
        password_hash=hash_password("ExistingPassword123!"),
        role="student",
        email_verified=True,
    )
    db_session.add(user)
    db_session.commit()

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "existing_student@thapar.edu",
            "password": "ExistingPassword123!",
        },
    )
    assert response.status_code == 200
    assert "access_token" in response.json()


def test_refinement_4_hmac_sha256_hashing_and_timing_safety():
    """
    Refinement 4: Dedicated EMAIL_OTP_SECRET is used for HMAC-SHA256,
    different from standard MD5/SHA1, generating a 64-character hex digest.
    """
    otp = generate_six_digit_otp()
    assert len(otp) == 6
    assert otp.isdigit()

    hashed = hash_otp(otp)
    assert len(hashed) == 64  # SHA256 length in hex
    assert verify_otp_hash(otp, hashed) is True
    assert verify_otp_hash("000000", hashed) is False
