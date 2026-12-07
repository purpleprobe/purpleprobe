"""Rate limiting configuration to prevent abuse and brute force attacks.

Uses slowapi for in-memory rate limiting. For production with multiple workers,
consider using Redis-backed rate limiting via slowapi's redis storage backend.
"""
from slowapi import Limiter
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from fastapi import Request
from fastapi.responses import JSONResponse


def get_client_identifier(request: Request) -> str:
    """
    Get client identifier for rate limiting.
    Uses IP address, but can be extended to use user ID for authenticated requests.
    """
    # For authenticated requests, we could use user ID from JWT
    # For now, use IP address as the identifier
    return get_remote_address(request)


# Initialize rate limiter
limiter = Limiter(
    key_func=get_client_identifier,
    default_limits=["100/minute", "2000/hour"],  # Global defaults
    storage_uri="memory://",  # Use Redis in production: "redis://localhost:6379"
)


def rate_limit_exceeded_handler(request: Request, exc: RateLimitExceeded) -> JSONResponse:
    """Custom handler for rate limit exceeded errors."""
    return JSONResponse(
        status_code=429,
        content={
            "detail": "Rate limit exceeded. Please try again later.",
            "retry_after": exc.detail,
        },
        headers={"Retry-After": str(exc.detail)},
    )
