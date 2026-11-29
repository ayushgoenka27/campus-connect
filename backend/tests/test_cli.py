"""
Tests for Admin CLI Provisioning (app.cli create-admin)
"""
import pytest
from app.cli import create_admin_account
from app.models.user import User
from app.models.moderation_log import ModerationLog
from app.core.security import verify_password
from sqlalchemy import select


def test_cli_create_admin_success(db_session, monkeypatch):
    # Monkeypatch SessionLocal to return db_session
    monkeypatch.setattr("app.cli.SessionLocal", lambda: db_session)

    admin = create_admin_account(
        full_name="Super Admin",
        username="superadmin",
        email="superadmin@thapar.edu",
        password="AdminSecurePassword123!",
        confirm_password="AdminSecurePassword123!",
    )

    assert admin.id is not None
    assert admin.username == "superadmin"
    assert admin.email == "superadmin@thapar.edu"
    assert admin.role == "admin"
    assert admin.is_active is True
    assert verify_password("AdminSecurePassword123!", admin.password_hash)

    # Check moderation log
    log = db_session.scalar(
        select(ModerationLog).where(
            ModerationLog.action == "cli_provision_admin",
            ModerationLog.target_id == admin.id,
        )
    )
    assert log is not None
    assert log.admin_id == admin.id


def test_cli_rejects_password_mismatch(db_session, monkeypatch):
    monkeypatch.setattr("app.cli.SessionLocal", lambda: db_session)

    with pytest.raises(ValueError, match="Passwords do not match"):
        create_admin_account(
            full_name="Admin",
            username="admin_diff",
            email="admin_diff@thapar.edu",
            password="Password123!",
            confirm_password="DifferentPassword123!",
        )


def test_cli_rejects_short_password(db_session, monkeypatch):
    monkeypatch.setattr("app.cli.SessionLocal", lambda: db_session)

    with pytest.raises(ValueError, match="at least 8 characters"):
        create_admin_account(
            full_name="Admin",
            username="admin_short",
            email="admin_short@thapar.edu",
            password="short",
            confirm_password="short",
        )


def test_cli_prevents_silent_elevation_of_student(db_session, monkeypatch):
    monkeypatch.setattr("app.cli.SessionLocal", lambda: db_session)

    # First create a student
    student = User(
        full_name="Regular Student",
        username="reg_student",
        email="student@thapar.edu",
        password_hash="argon2_dummy",
        role="student",
        is_active=True,
    )
    db_session.add(student)
    db_session.commit()

    # Attempt to provision admin with same username
    with pytest.raises(ValueError, match="already exists as a student account"):
        create_admin_account(
            full_name="Elevated Student",
            username="reg_student",
            email="other@thapar.edu",
            password="Password123!",
            confirm_password="Password123!",
        )

    # Attempt to provision admin with same email
    with pytest.raises(ValueError, match="already exists as a student account"):
        create_admin_account(
            full_name="Elevated Student",
            username="other_username",
            email="student@thapar.edu",
            password="Password123!",
            confirm_password="Password123!",
        )


def test_cli_duplicate_admin_rejected(db_session, monkeypatch):
    monkeypatch.setattr("app.cli.SessionLocal", lambda: db_session)

    create_admin_account(
        full_name="First Admin",
        username="admin_unique",
        email="admin_unique@thapar.edu",
        password="Password123!",
        confirm_password="Password123!",
    )

    with pytest.raises(ValueError, match="Administrator account .* already exists"):
        create_admin_account(
            full_name="Second Admin",
            username="admin_unique",
            email="different@thapar.edu",
            password="Password123!",
            confirm_password="Password123!",
        )
