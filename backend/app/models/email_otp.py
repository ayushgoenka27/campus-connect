from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.user import User


class EmailVerificationOTP(Base):
    """
    Persistent store for student registration email OTPs (FR-AUTH-1, SEC-EMAIL-OTP).

    Design Decisions:
    - otp_hash stores HMAC-SHA256 hash using EMAIL_OTP_SECRET; plaintext OTP is never persisted.
    - user_id is foreign-keyed to users.id with cascade delete.
    - attempts tracks failed verification entries (max 5).
    - resend_available_at enforces the 60-second cooldown period between OTP re-issues.
    - is_consumed is set to True upon successful verification or when superseded by a new OTP.
    """

    __tablename__ = "email_verification_otps"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True,
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    otp_hash: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
    )

    expires_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        index=True,
    )

    attempts: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )

    max_attempts: Mapped[int] = mapped_column(
        Integer,
        default=5,
        nullable=False,
    )

    resend_available_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
    )

    is_consumed: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        index=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )

    # Relationships
    user: Mapped["User"] = relationship(
        "User",
        foreign_keys=[user_id],
        lazy="select",
    )
