"""In-memory sliding-window rate limiting middleware for sensitive endpoints."""

from collections import defaultdict, deque
import threading
import time

from fastapi import Request, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.config import settings
from app.middlewares.logger_utils import extract_client_info

_PREFIX = settings.API_V1_PREFIX.rstrip("/")

RATE_LIMIT_RULES: dict[tuple[str, str], tuple[int, int]] = {
    ("POST", f"{_PREFIX}/auth/candidate/login"): (10, 60),
    ("POST", f"{_PREFIX}/auth/recruiter/login"): (10, 60),
    ("POST", f"{_PREFIX}/auth/admin/login"): (10, 60),
    ("POST", f"{_PREFIX}/auth/candidate/register"): (10, 60),
    ("POST", f"{_PREFIX}/auth/recruiter/register"): (10, 60),
    ("POST", f"{_PREFIX}/auth/forgot-password"): (5, 60),
    ("POST", f"{_PREFIX}/auth/reset-password"): (5, 60),
    ("POST", f"{_PREFIX}/resumes/upload"): (10, 60),
    ("POST", f"{_PREFIX}/resumes/analyze"): (10, 60),
    ("POST", f"{_PREFIX}/chatbot/ask"): (20, 60),
}

_lock = threading.Lock()
_request_buckets: dict[tuple[str, str, str], deque[float]] = defaultdict(deque)


def reset_rate_limiter() -> None:
    """Xóa toàn bộ bộ đếm rate limit (dùng cho unit test)."""
    with _lock:
        _request_buckets.clear()


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Giới hạn tần suất request theo IP trên các endpoint nhạy cảm (OWASP API4/Brute Force)."""

    async def dispatch(self, request: Request, call_next):
        if not settings.RATE_LIMIT_ENABLED:
            return await call_next(request)

        method = request.method.upper()
        path = request.url.path.rstrip("/")
        rule = RATE_LIMIT_RULES.get((method, path))
        if rule is None:
            return await call_next(request)

        max_requests, window_seconds = rule
        client_ip, _ = extract_client_info(request)
        bucket_key = (client_ip, method, path)
        now = time.monotonic()
        cutoff = now - window_seconds

        with _lock:
            bucket = _request_buckets[bucket_key]
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()

            if len(bucket) >= max_requests:
                retry_after = max(1, int(window_seconds - (now - bucket[0])) + 1)
                return JSONResponse(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    content={
                        "detail": "Bạn đã gửi quá nhiều yêu cầu. Vui lòng thử lại sau vài giây."
                    },
                    headers={
                        "Retry-After": str(retry_after),
                        "X-RateLimit-Limit": str(max_requests),
                        "X-RateLimit-Remaining": "0",
                    },
                )

            bucket.append(now)
            remaining = max(0, max_requests - len(bucket))

        response = await call_next(request)
        response.headers.setdefault("X-RateLimit-Limit", str(max_requests))
        response.headers.setdefault("X-RateLimit-Remaining", str(remaining))
        return response
