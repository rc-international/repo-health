"""Security middleware implementation."""
from fastapi import FastAPI, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from src.config import settings

# Initialize rate limiter
limiter = Limiter(key_func=get_remote_address)


def get_remote_address_with_fallback(request: Request) -> str:
    """
    Get remote address with fallback for various proxy scenarios.

    Args:
        request: FastAPI request object

    Returns:
        str: Client IP address
    """
    # Check for forwarded headers (behind proxy/load balancer)
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        # Take the first IP in the chain
        return forwarded.split(",")[0].strip()

    # Check for Cloudflare
    cf_connecting_ip = request.headers.get("CF-Connecting-IP")
    if cf_connecting_ip:
        return cf_connecting_ip

    # Fall back to direct client address
    return get_remote_address(request)


def setup_middleware(app: FastAPI) -> None:
    """
    Set up all security middleware for the FastAPI application.

    Args:
        app: FastAPI application instance
    """
    # Set up CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        max_age=600,
    )

    # Set up GZip middleware for response compression
    app.add_middleware(GZipMiddleware, minimum_size=1000)

    # Set up rate limiting state
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)


async def get_current_user(request: Request) -> dict | None:
    """
    Get current user from JWT token in Authorization header.

    Args:
        request: FastAPI request object

    Returns:
        dict | None: User information if token is valid, None otherwise
    """
    authorization = request.headers.get("Authorization")
    if not authorization:
        return None

    if not authorization.startswith("Bearer "):
        return None

    token = authorization.replace("Bearer ", "")

    # Token validation is handled by the JWT dependency
    # This is a simplified placeholder for the dependency injection
    from src.dependencies.auth import decode_token

    try:
        payload = decode_token(token)
        return {"user_id": payload.get("sub")}
    except Exception:
        return None


class SecurityHeadersMiddleware:
    """Middleware to add security headers to all responses."""

    async def __call__(self, request: Request, call_next):
        """Process request and add security headers to response."""
        response: Response = await call_next(request)

        # Add security headers
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"

        # HTTPS enforcement in production
        if not settings.debug_mode:
            response.headers["Strict-Transport-Security"] = (
                "max-age=31536000; includeSubDomains; preload"
            )

        return response


def add_security_headers(app: FastAPI) -> None:
    """
    Add security headers middleware to the FastAPI application.

    Args:
        app: FastAPI application instance
    """
    security_headers = SecurityHeadersMiddleware()
    app.middleware("http")(security_headers)
