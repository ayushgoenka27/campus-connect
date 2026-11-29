"""
OTP Generation & Cryptographic Hashing Utilities (FR-AUTH-1, SEC-EMAIL-OTP)

Implements cryptographically secure 6-digit OTP generation and HMAC-SHA256
hashing using a dedicated EMAIL_OTP_SECRET pepper. Plaintext OTPs are never stored.
"""
import hashlib
import hmac
import secrets

from app.core.config import settings


def generate_six_digit_otp() -> str:
    """Generates a cryptographically secure random 6-digit numeric OTP."""
    digits = "0123456789"
    return "".join(secrets.choice(digits) for _ in range(6))


def hash_otp(otp: str) -> str:
    """
    Computes HMAC-SHA256 hash of the 6-digit OTP using the dedicated email_otp_secret.
    Guarantees that a compromised database dump cannot be cracked offline with
    rainbow tables for the 1,000,000 OTP space without the secret key.
    """
    secret = settings.email_otp_secret.encode("utf-8")
    cleaned_otp = otp.strip().encode("utf-8")
    return hmac.new(secret, cleaned_otp, hashlib.sha256).hexdigest()


def verify_otp_hash(candidate_otp: str, stored_hash: str) -> bool:
    """Constant-time comparison to prevent timing attacks."""
    candidate_hash = hash_otp(candidate_otp)
    return hmac.compare_digest(candidate_hash, stored_hash)
