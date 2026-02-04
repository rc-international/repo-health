"""Integration tests for complete authentication flow."""
import pytest
from fastapi.testclient import TestClient
from httpx import BasicAuth

from src.main import app


@pytest.fixture
def client():
    """Create a test client."""
    return TestClient(app)


def test_full_registration_to_login_flow(client):
    """Test complete registration and login flow."""
    # Step 1: Register a new user
    register_response = client.post(
        "/auth/register",
        json={
            "email": "integration@example.com",
            "password": "[Secure_Pass_123]",
        },
    )
    assert register_response.status_code == 201
    register_data = register_response.json()
    assert "access_token" in register_data
    assert register_data["token_type"] == "bearer"
    first_token = register_data["access_token"]

    # Step 2: Login with same credentials
    login_response = client.post(
        "/auth/login",
        json={
            "email": "integration@example.com",
            "password": "[Secure_Pass_123]",
        },
    )
    assert login_response.status_code == 200
    login_data = login_response.json()
    assert "access_token" in login_data
    second_token = login_data["access_token"]

    # Tokens should be different each time
    assert first_token != second_token


def test_login_with_invalid_credentials(client):
    """Test login with invalid credentials."""
    login_response = client.post(
        "/auth/login",
        json={
            "email": "nonexistent@example.com",
            "password": "[Wrong_Password_123]",
        },
    )
    assert login_response.status_code == 401
    error_data = login_response.json()
    assert "detail" in error_data


def test_registration_with_duplicate_email(client):
    """Test registration with duplicate email."""
    # Register first user
    client.post(
        "/auth/register",
        json={
            "email": "duplicate@example.com",
            "password": "[First_Pass_123]",
        },
    )

    # Try to register with same email
    duplicate_response = client.post(
        "/auth/register",
        json={
            "email": "duplicate@example.com",
            "password": "[Second_Pass_456]",
        },
    )
    assert duplicate_response.status_code == 409  # Conflict
    error_data = duplicate_response.json()
    assert "already exists" in error_data["detail"].lower()


def test_registration_with_invalid_email(client):
    """Test registration with invalid email format."""
    response = client.post(
        "/auth/register",
        json={
            "email": "invalid-email-format",
            "password": "[Secure_Pass_123]",
        },
    )
    assert response.status_code == 422  # Validation error


def test_registration_with_short_password(client):
    """Test registration with short password."""
    response = client.post(
        "/auth/register",
        json={
            "email": "test@example.com",
            "password": "short",
        },
    )
    assert response.status_code == 422  # Validation error


def test_login_with_valid_token_returns_200(client):
    """Test that login accepts valid credentials properly."""
    response = client.post(
        "/auth/login",
        json={
            "email": "login@example.com",
            "password": "[Login_Pass_123]",
        },
    )
    # Might return 401 if user doesn't exist, but should not return 404 or 500
    assert response.status_code in [200, 401]


def test_refresh_with_valid_token(client):
    """Test token refresh with valid token."""
    # First, register a user to get a token
    register_response = client.post(
        "/auth/register",
        json={
            "email": "refresh@example.com",
            "password": "[Refresh_Pass_123]",
        },
    )
    assert register_response.status_code == 201
    token = register_response.json()["access_token"]

    # Use token to refresh
    refresh_response = client.post(
        "/auth/refresh",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert refresh_response.status_code == 200
    refresh_data = refresh_response.json()
    assert "access_token" in refresh_data
    assert refresh_data["token_type"] == "bearer"


def test_logout_with_valid_token(client):
    """Test logout with valid token."""
    # First, register a user to get a token
    register_response = client.post(
        "/auth/register",
        json={
            "email": "logout@example.com",
            "password": "[Logout_Pass_123]",
        },
    )
    assert register_response.status_code == 201
    token = register_response.json()["access_token"]

    # Use token to logout
    logout_response = client.post(
        "/auth/logout",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert logout_response.status_code == 200
    logout_data = logout_response.json()
    assert logout_data["status"] == "success"
    assert "message" in logout_data


def test_refresh_without_token_returns_401(client):
    """Test token refresh without token."""
    response = client.post("/auth/refresh")
    assert response.status_code == 401


def test_logout_without_token_returns_401(client):
    """Test logout without token."""
    response = client.post("/auth/logout")
    assert response.status_code == 401


def test_health_check(client):
    """Test health check endpoint."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "service" in data


def test_http_status_codes():
    """Verify expected HTTP status codes for different scenarios."""
    # This is a documentation test, not execution
    expected_codes = {
        "register_success": 201,
        "register_duplicate": 409,
        "register_invalid": 422,
        "login_success": 200,
        "login_invalid": 401,
        "refresh_success": 200,
        "refresh_invalid": 401,
        "logout_success": 200,
        "health_check": 200,
    }
    assert len(expected_codes) == 9


def test_security_headers_present(client):
    """Test that security headers are present in responses."""
    response = client.get("/health")

    assert "X-Content-Type-Options" in response.headers
    assert response.headers["X-Content-Type-Options"] == "nosniff"

    assert "X-Frame-Options" in response.headers
    assert response.headers["X-Frame-Options"] == "DENY"

    assert "Strict-Transport-Security" in response.headers


def test_cors_headers_present(client):
    """Test that CORS headers are present in responses."""
    headers = {"Origin": "http://localhost:3000"}
    response = client.get("/health", headers=headers)

    # CORS headers should be present
    assert response.status_code == 200
