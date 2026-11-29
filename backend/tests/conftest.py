import pytest
from unittest.mock import AsyncMock, patch
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from starlette.testclient import TestClient

from app.main import app
from app.models.base import Base
from app.db.dependencies import get_db
from app.core.config import settings
from app.core.rate_limit import limiter

# Use an in-memory SQLite database for deterministic, isolated unit testing
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(autouse=True)
def mock_email_service():
    """
    Mock email delivery for the entire test suite.

    Prevents any real SMTP connections or terminal OTP simulation during automated
    tests. Tests that need to assert on email sending can override this fixture
    locally or use unittest.mock.patch directly.
    """
    with patch(
        "app.services.email_service.send_verification_otp_email",
        new_callable=AsyncMock,
        return_value=True,
    ):
        yield


@pytest.fixture(scope="session", autouse=True)
def setup_database():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(autouse=True)
def manage_rate_limiting():
    """Disable rate limiter by default during unit tests to avoid false-positive 429s.
    Targeted security tests in test_security_p7.py enable it explicitly."""
    original = settings.rate_limit_enabled
    settings.rate_limit_enabled = False
    limiter.reset()
    yield
    settings.rate_limit_enabled = original
    limiter.reset()


@pytest.fixture(autouse=True)
def manage_email_verification():
    """Enable auto-verification by default for legacy tests (e.g. posts, messages,
    announcements, community) whose setup steps register and immediately log in.
    Targeted email verification tests in test_email_verification.py disable this explicitly."""
    original = getattr(settings, "auto_verify_email_on_register", False)
    settings.auto_verify_email_on_register = True
    yield
    settings.auto_verify_email_on_register = original


@pytest.fixture(autouse=True)
def manage_test_domains():
    """Allow test email domains (e.g. test.com, university.edu) for legacy test suite registration."""
    original = settings.allowed_email_domains
    settings.allowed_email_domains = ["thapar.edu", "test.com", "university.edu", "campus.edu", "example.com"]
    yield
    settings.allowed_email_domains = original


@pytest.fixture
def db_session():
    connection = engine.connect()
    transaction = connection.begin()
    session = TestingSessionLocal(bind=connection)

    yield session

    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()

