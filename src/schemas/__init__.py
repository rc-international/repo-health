"""Schemas package initialization."""
from src.schemas.auth import (
    LoginRequest,
    UserRegistration,
    TokenResponse,
)

__all__ = [
    "LoginRequest",
    "UserRegistration",
    "TokenResponse",
]
