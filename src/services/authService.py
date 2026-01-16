"""Authentication service."""
from datetime import timedelta
from typing import Optional

from passlib.context import CryptContext
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.config import settings
from src.dependencies.auth import create_access_token
from src.models.user import User

# Password hashing context
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


class AuthService:
    """Service for authentication operations."""

    @staticmethod
    def hash_password(password: str) -> str:
        """
        Hash a password using bcrypt.

        Args:
            password: Plain text password

        Returns:
            str: Hashed password
        """
        return pwd_context.hash(password, rounds=settings.password_bcrypt_rounds)

    @staticmethod
    def verify_password(plain_password: str, hashed_password: str) -> bool:
        """
        Verify a password against its hash.

        Args:
            plain_password: Plain text password
            hashed_password: Hashed password

        Returns:
            bool: True if password matches, False otherwise
        """
        return pwd_context.verify(plain_password, hashed_password)

    @staticmethod
    async def create_user(session: AsyncSession, email: str, password: str) -> User:
        """
        Create a new user.

        Args:
            session: Database session
            email: User email
            password: Plain text password

        Returns:
            User: Created user object

        Raises:
            ValueError: If user with email already exists
        """
        # Check if user already exists
        result = await session.execute(select(User).where(User.email == email))
        existing_user = result.scalar_one_or_none()

        if existing_user is not None:
            raise ValueError("User with this email already exists")

        # Create user
        hashed_password = AuthService.hash_password(password)
        user = User(
            email=email,
            password_hash=hashed_password,
            failed_login_attempts=0,
        )

        session.add(user)
        await session.flush()
        await session.refresh(user)

        return user

    @staticmethod
    async def authenticate_user(
        session: AsyncSession, email: str, password: str
    ) -> Optional[User]:
        """Authenticate a user with email and password.

        Args:
            session: Database session
            email: User email
            password: Plain text password

        Returns:
            Optional[User]: User if authentication successful, None otherwise
        """
        from zoneinfo import ZoneInfo

        result = await session.execute(select(User).where(User.email == email))
        user = result.scalar_one_or_none()

        if user is None:
            return None

        # Check if account is locked
        timezone = ZoneInfo("UTC")
        if user.locked_until and user.locked_until > datetime.now(timezone):
            return None

        if not AuthService.verify_password(password, user.password_hash):
            return None

        return user

    @staticmethod
    async def increment_failed_login_attempts(session: AsyncSession, user: User) -> User:
        """Increment failed login attempts for a user.

        Args:
            session: Database session
            user: User object

        Returns:
            User: Updated user object
        """
        from datetime import datetime
        from zoneinfo import ZoneInfo

        timezone = ZoneInfo("UTC")
        user.failed_login_attempts += 1

        # Lock account if max attempts reached
        if user.failed_login_attempts >= settings.max_failed_login_attempts:
            lockout_time = datetime.now(timezone) + timedelta(
                minutes=settings.lockout_duration_minutes
            )
            user.locked_until = lockout_time

        await session.flush()
        await session.refresh(user)

        return user

    @staticmethod
    async def reset_failed_login_attempts(session: AsyncSession, user: User) -> User:
        """
        Reset failed login attempts for a user after successful login.

        Args:
            session: Database session
            user: User object

        Returns:
            User: Updated user object
        """
        user.failed_login_attempts = 0
        user.locked_until = None

        await session.flush()
        await session.refresh(user)

        return user

    @staticmethod
    def generate_token_response(user_id: int) -> dict:
        """
        Generate JWT token response for a user.

        Args:
            user_id: User ID

        Returns:
            dict: Token response with access_token, token_type, and expires_in
        """
        access_token = create_access_token(
            data={"sub": str(user_id)},
            expires_delta=timedelta(minutes=settings.access_token_expire_minutes),
        )

        return {
            "access_token": access_token,
            "token_type": "bearer",
            "expires_in": settings.access_token_expire_minutes * 60,
        }
