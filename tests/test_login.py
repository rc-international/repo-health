"""Tests for user login endpoint."""
import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime, timedelta

from src.services.authService import AuthService
from src.schemas.auth import LoginRequest
from fastapi.testclient import TestClient
from src.main import app


@pytest.fixture
def client():
    """Create a test client."""
    return TestClient(app)


@pytest.mark.asyncio(scope="function")
async def test_authenticate_user_success(test_session: AsyncSession):
    """Test successful user authentication."""
    # Create user first
    user = await AuthService.create_user(
        session=test_session,
        email="test@example.com",
        password="[test_pass_123]",
    )

    # Authenticate with correct credentials
    authenticated_user = await AuthService.authenticate_user(
        session=test_session,
        email="test@example.com",
        password="[test_pass_123]",
    )

    assert authenticated_user is not None
    assert authenticated_user.id == user.id
    assert authenticated_user.email == "test@example.com"


@pytest.mark.asyncio(scope="function")
async def test_authenticate_user_wrong_password(test_session: AsyncSession):
    """Test authentication with wrong password."""
    # Create user first
    await AuthService.create_user(
        session=test_session,
        email="test@example.com",
        password="testpass123",
    )

    # Authenticate with wrong password
    authenticated_user = await AuthService.authenticate_user(
        session=test_session,
        email="test@example.com",
        password="[wrong_pass]",
    )

    assert authenticated_user is None


@pytest.mark.asyncio(scope="function")
async def test_authenticate_user_not_exists(test_session: AsyncSession):
    """Test authentication with non-existent user."""
    authenticated_user = await AuthService.authenticate_user(
        session=test_session,
        email="nonexist@example.com",
        password="[test_pass_123]",
    )

    assert authenticated_user is None


@pytest.mark.asyncio(scope="function")
async def test_increment_failed_login_attempts(test_session: AsyncSession):
    """Test incrementing failed login attempts."""
    from zoneinfo import ZoneInfo

    # Create user first
    user = await AuthService.create_user(
        session=test_session,
        email="test@example.com",
        password="[test_pass_123]",
    )

    # Increment failed attempts
    updated_user = await AuthService.increment_failed_login_attempts(
        session=test_session,
        user=user,
    )

    assert updated_user.failed_login_attempts == 1

    # Increment to max attempts
    for _ in range(settings.max_failed_login_attempts):
        updated_user = await AuthService.increment_failed_login_attempts(
            session=test_session,
            user=updated_user,
        )

    # Account should be locked
    assert updated_user.failed_login_attempts >= settings.max_failed_login_attempts
    assert updated_user.locked_until is not None
    timezone = ZoneInfo("UTC")
    assert updated_user.locked_until > datetime.now(timezone)


@pytest.mark.asyncio(scope="function")
async def test_reset_failed_login_attempts(test_session: AsyncSession):
    """Test resetting failed login attempts."""
    # Create user first
    user = await AuthService.create_user(
        session=test_session,
        email="test@example.com",
        password="[test_pass_123]",
    )

    # Increment failed attempts
    user = await AuthService.increment_failed_login_attempts(session=test_session, user=user)

    # Reset after successful login
    reset_user = await AuthService.reset_failed_login_attempts(session=test_session, user=user)

    assert reset_user.failed_login_attempts == 0
    assert reset_user.locked_until is None


def test_login_request_schema():
    """Test LoginRequest schema validation."""
    valid_data = LoginRequest(
        email="test@example.com",
        password="[password_123]",
    )
    assert valid_data.email == "test@example.com"
    assert valid_data.password == "[password_123]"


def test_login_endpoint_structure(client):
    """Test login endpoint structure."""
    response = client.post(
        "/auth/login",
        json={
            "email": "test@example.com",
            "password": "[password_123]",
        },
    )
    # Should not return 404
    assert response.status_code != 404
