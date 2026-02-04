"""Tests for database models."""
import pytest
from datetime import datetime

from src.models.user import User


def test_user_model_construction():
    """Test that User model can be constructed correctly."""
    user = User(
        email="test@example.com",
        password_hash="[hashed_password_placeholder_123]",
        failed_login_attempts=0,
    )
    assert user.email == "test@example.com"
    assert user.password_hash == "[hashed_password_placeholder_123]"
    assert user.failed_login_attempts == 0
    assert user.locked_until is None
    # Note: SQLAlchemy doesn't set defaults until flush/commit, so these may be None
    assert user.id is None or isinstance(user.id, int)


def test_user_model_repr():
    """Test User model string representation."""
    user = User(
        id=1,
        email="test@example.com",
        password_hash="[hashed_password_placeholder_123]",
    )
    repr_str = repr(user)
    assert "User" in repr_str
    assert "1" in repr_str
    assert "test@example.com" in repr_str


def test_user_model_with_all_fields():
    """Test User model with all fields populated."""
    test_datetime = datetime(2024, 1, 16, 12, 0, 0)
    user = User(
        id=123,
        email="full@example.com",
        password_hash="[hashed_password_placeholder_456]",
        failed_login_attempts=3,
        locked_until=test_datetime,
        created_at=test_datetime,
        updated_at=test_datetime,
    )
    assert user.id == 123
    assert user.email == "full@example.com"
    assert user.password_hash == "[hashed_password_placeholder_456]"
    assert user.failed_login_attempts == 3
    assert user.locked_until == test_datetime
    assert user.created_at == test_datetime
    assert user.updated_at == test_datetime
