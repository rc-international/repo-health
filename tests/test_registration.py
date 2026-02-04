"""Tests for user registration endpoint."""
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from src.schemas.auth import UserRegistration
from src.services.authService import AuthService
from fastapi.testclient import TestClient
from src.main import app


@pytest.fixture
def client():
    """Create a test client."""
    return TestClient(app)


@pytest.mark.asyncio
async def test_hash_password():
    """Test password hashing."""
    # Using a shorter password to avoid bcrypt limitation
    plain_password = "testpass123"
    hashed_password = AuthService.hash_password(plain_password)

    assert hashed_password != plain_password
    assert len(hashed_password) > 0
    assert "$" in hashed_password  # bcrypt hashes contain $


@pytest.mark.asyncio
async def test_verify_password():
    """Test password verification."""
    # Using a shorter password to avoid bcrypt limitation
    plain_password = "[test_pass_123]"
    hashed_password = AuthService.hash_password(plain_password)

    assert AuthService.verify_password(plain_password, hashed_password) is True
    assert AuthService.verify_password("[wrong_pass]", hashed_password) is False


@pytest.mark.asyncio(scope="function")
async def test_create_user(test_session: AsyncSession):
    """Test creating a new user."""
    user = await AuthService.create_user(
        session=test_session,
        email="test@example.com",
        password="[test_pass_123]",
    )

    assert user.id is not None
    assert user.email == "test@example.com"
    assert user.password_hash != "[test_pass_123]"
    assert user.failed_login_attempts == 0
    assert user.locked_until is None


@pytest.mark.asyncio(scope="function")
async def test_create_duplicate_user(test_session: AsyncSession):
    """Test that duplicate emails are prevented."""
    # Create first user
    await AuthService.create_user(
        session=test_session,
        email="duplicate@example.com",
        password="[test_pass_123]",
    )

    # Try to create duplicate user
    with pytest.raises(ValueError, match="already exists"):
        await AuthService.create_user(
            session=test_session,
            email="duplicate@example.com",
            password="[test_pass_456]",
        )


def test_generate_token_response():
    """Test token response generation."""
    user_id = 1
    token_response = AuthService.generate_token_response(user_id)

    assert "access_token" in token_response
    assert token_response["token_type"] == "bearer"
    assert "expires_in" in token_response
    assert token_response["expires_in"] > 0


def test_user_registration_schema():
    """Test UserRegistration schema validation."""
    # Valid email
    valid_data = UserRegistration(
        email="test@example.com",
        password="[password_123]",
    )
    assert valid_data.email == "test@example.com"
    assert valid_data.password == "[password_123]"

    # Invalid email (too short password)
    with pytest.raises(Exception):
        UserRegistration(email="test@example.com", password="short")


def test_registration_endpoint_structure(client):
    """Test registration endpoint structure."""
    # The endpoint should exist (returns correct status for invalid input)
    response = client.post(
        "/auth/register",
        json={
            "email": "invalid-email",
            "password": "short",
        },
    )
    # Should not return 404
    assert response.status_code != 404
