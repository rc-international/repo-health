"""Tests for FastAPI application."""
import pytest
from fastapi.testclient import TestClient

from src.main import app


@pytest.fixture
def client():
    """Create a test client."""
    return TestClient(app)


def test_health_check(client):
    """Test health check endpoint."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy", "service": "user-auth-api"}


def test_app_exists():
    """Test that FastAPI app exists."""
    assert app is not None
    assert app.title == "User Authentication API"
    assert app.version == "0.1.0"
