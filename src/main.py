"""FastAPI application entry point."""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from src.config import settings
from src.database import engine, get_db
from src.middleware.security import add_security_headers, setup_middleware
from src.routers import auth


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Startup
    print("Starting up application...")
    yield
    # Shutdown
    print("Shutting down application...")
    await engine.dispose()


app = FastAPI(
    title="User Authentication API",
    description="Production-ready user authentication API with JWT tokens",
    version="0.1.0",
    lifespan=lifespan,
)

# Set up middleware
setup_middleware(app)
add_security_headers(app)

# Add exception handler for rate limiting
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Include routers
app.include_router(auth.router, prefix="/auth", tags=["authentication"])

# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "user-auth-api"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "src.main:app",
        host=settings.app_host,
        port=settings.app_port,
        reload=settings.debug_mode,
    )
