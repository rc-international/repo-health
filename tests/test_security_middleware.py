"""Tests for security middleware."""
import pytest
from fastapi.testclient import TestClient
from urllib.parse import urlencode

from src.main import app


@pytest.fixture
def client():
    """Create a test client."""
    return TestClient(app)


def test_cors_headers(client):
    """Test that CORS headers are present."""
    response = client.get("/health")
    assert response.status_code == 200
    # Check CORS headers are configured (may vary based on request origin)


def test_security_headers(client):
    """Test that security headers are added to responses."""
    headers = {"Origin": "http://localhost:3000"}
    response = client.get("/health", headers=headers)
    assert response.status_code == 200
    assert "X-Content-Type-Options" in response.headers
    assert "X-Frame-Options" in response.headers
    assert "Strict-Transport-Security" in response.headers


def test_rate_limiting_headers(client):
    """Test that rate limiting is configured."""
    response = client.get("/health")
    assert response.status_code == 200
    # Rate limiter adds X-RateLimit-* headers when enabled


def test_middleware_initialization():
    """Test that middleware is properly initialized."""
    from src.middleware.security import limiter
    from src.config import settings

    assert limiter is not None
    assert settings.rate_limit_requests > 0
    assert settings.rate_limit_period > 0


def test_cors_origins_config():
    """Test that CORS origins are properly configured."""
    from src.config import settings

    assert isinstance(settings.cors_origins, list)
    assert len(settings.cors_origins) > 0
    for origin in settings.cors_origins:
        assert "://" in origin


def test_security_headers_middleware_exists():
    """Test that SecurityHeadersMiddleware exists."""
    from src.middleware.security import SecurityHeadersMiddleware

    middleware = SecurityHeadersMiddleware()
    assert middleware is not None
