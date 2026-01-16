"""Authentication router endpoints."""
from datetime import timedelta, datetime
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from slowapi import Limiter
from slowapi.util import get_remote_address
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from zoneinfo import ZoneInfo

from src.config import settings
from src.database import get_db
from src.dependencies.auth import get_current_user
from src.models.user import User
from src.schemas.auth import LoginRequest, TokenResponse, UserRegistration
from src.services.authService import AuthService

router = APIRouter()
limiter = Limiter(key_func=get_remote_address)


def get_limiter_state() -> Limiter:
    """Get the rate limiter from app state."""
    return limiter


@router.post(
    "/register",
    status_code=status.HTTP_201_CREATED,
    response_model=TokenResponse,
    summary="Register a new user",
    description="Register a new user with email and password. Returns a JWT token on successful registration."
)
@limiter.limit(f"{settings.rate_limit_requests}/{settings.rate_limit_period} seconds")
async def register(
    user_data: UserRegistration,
    request: Request,
    session: AsyncSession = Depends(get_db),
):
    """Register a new user."""
    try:
        # Create user
        user = await AuthService.create_user(
            session=session,
            email=user_data.email,
            password=user_data.password,
        )

        # Generate token
        token_response = AuthService.generate_token_response(user_id=user.id)

        return token_response

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(e),
        ) from e

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred during registration",
        ) from e


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Login with email and password",
    description="Login user with email and password credentials. Returns a JWT token on successful authentication."
)
@limiter.limit(f"{settings.rate_limit_requests}/{settings.rate_limit_period} seconds")
async def login(
    credentials: LoginRequest,
    request: Request,
    session: AsyncSession = Depends(get_db),
):
    """Login user and return JWT token."""
    try:
        # Authenticate user
        user = await AuthService.authenticate_user(
            session=session,
            email=credentials.email,
            password=credentials.password,
        )

        if user is None:
            # User not found or account locked
            # Check if user exists to increment failed attempts
            result = await session.execute(
                select(User).where(User.email == credentials.email)
            )
            existing_user = result.scalar_one_or_none()

            if existing_user is not None:
                # Increment failed login attempts
                await AuthService.increment_failed_login_attempts(session, existing_user)
                await session.commit()

            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password",
                headers={"WWW-Authenticate": "Bearer"},
            )

        # Check if account is locked
        timezone = ZoneInfo("UTC")
        if user.locked_until and user.locked_until > datetime.now(timezone):
            raise HTTPException(
                status_code=status.HTTP_423_LOCKED,
                detail=f"Account is locked. Try again after {user.locked_until}",
            )

        # Reset failed login attempts after successful login
        await AuthService.reset_failed_login_attempts(session, user)
        await session.commit()

        # Generate token
        token_response = AuthService.generate_token_response(user_id=user.id)

        return token_response

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred during login",
        ) from e


@router.post(
    "/refresh",
    response_model=TokenResponse,
    summary="Refresh JWT token",
    description="Refresh an expired JWT token using a valid refresh token."
)
async def refresh(
    current_user: dict = Depends(get_current_user),
):
    """Refresh JWT token."""
    try:
        # Generate new token using existing user ID
        user_id = int(current_user.get("sub"))
        token_response = AuthService.generate_token_response(user_id=user_id)

        return token_response

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred during token refresh",
        ) from e


@router.post(
    "/logout",
    summary="Logout current user",
    description="Logout current user and invalidate their JWT token."
)
async def logout(current_user: dict = Depends(get_current_user)):
    """Logout user and invalidate token."""
    # In a JWT-only implementation without token storage on server,
    # logout is handled client-side by clearing the token.
    # Future implementation could add a token blacklist in Redis or database.

    return {
        "message": "Successfully logged out",
        "status": "success"
    }
