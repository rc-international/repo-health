"""Tests for configuration module."""
import pytest

from src.config import settings


def test_settings_loaded():
    """Test that settings are loaded correctly."""
    assert settings.app_name == "dtest"
    assert settings.app_version == "0.1.0"
    assert settings.app_port == 8000


def test_security_settings():
    """Test that security settings are configured."""
    assert settings.secret_key is not None
    assert settings.algorithm == "HS256"
    assert settings.access_token_expire_minutes > 0


def test_database_settings():
    """Test that database settings are configured."""
    assert settings.database_url is not None
    assert settings.database_url.startswith("postgresql://")


def test_rate_limit_settings():
    """Test that rate limiting settings are configured."""
    assert settings.rate_limit_requests > 0
    assert settings.rate_limit_period > 0


def test_cors_settings():
    """Test that CORS settings are configured."""
    assert isinstance(settings.cors_origins, list)
    assert len(settings.cors_origins) > 0
