"""Shared PostgreSQL-backed rate limiting middleware (with in-memory fallback) for sensitive endpoints."""

from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
import logging
import threading
import time

from fastapi import Request, status
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from starlette.concurrency import run_in_threadpool
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.config import settings
from app.core.database import engine
from app.middlewares.logger_utils import extract_client_info

logger = logging.getLogger(__name__)
_PREFIX = settings.API_V1_PREFIX.rstrip("/")

RATE_LIMIT_RULES: dict[tuple[str, str], tuple[int, int]] = {
    ("POST", f"{_PREFIX}/auth/candidate/login"): (10, 60),
    ("POST", f"{_PREFIX}/auth/recruiter/login"): (10, 60),
    ("POST", f"{_PREFIX}/auth/admin/login"): (10, 60),
    ("POST", f"{_PREFIX}/auth/candidate/register"): (10, 60),
    ("POST", f"{_PREFIX}/auth/recruiter/register"): (10, 60),
    ("POST", f"{_PREFIX}/auth/register/send-code"): (5, 60),
    ("POST", f"{_PREFIX}/auth/forgot-password"): (5, 60),
    ("POST", f"{_PREFIX}/auth/reset-password"): (5, 60),
    ("POST", f"{_PREFIX}/resumes/upload"): (10, 60),
    ("POST", f"{_PREFIX}/resumes/analyze"): (10, 60),
    ("POST", f"{_PREFIX}/chatbot/ask"): (20, 60),
}

_lock = threading.Lock()
_table_ready = False
_fallback_buckets: dict[str, deque[float]] = defaultdict(deque)

_ENSURE_TABLE_SQL = text(
    """
    CREATE TABLE IF NOT EXISTS public.rate_limit_buckets (
        bucket_key TEXT PRIMARY KEY,
        window_start TIMESTAMPTZ NOT NULL,
        request_count INTEGER NOT NULL DEFAULT 1
    );
    """
)

_UPSERT_BUCKET_SQL = text(
    """
    INSERT INTO public.rate_limit_buckets (bucket_key, window_start, request_count)
    VALUES (:bucket_key, :now, 1)
    ON CONFLICT (bucket_key) DO UPDATE SET
        request_count = CASE
            WHEN rate_limit_buckets.window_start <= :cutoff THEN 1
            ELSE rate_limit_buckets.request_count + 1
        END,
        window_start = CASE
            WHEN rate_limit_buckets.window_start <= :cutoff THEN :now
            ELSE rate_limit_buckets.window_start
        END
    RETURNING request_count, window_start;
    """
)


def _ensure_table() -> None:
    global _table_ready
    if _table_ready:
        return
    with _lock:
        if _table_ready:
            return
        with engine.begin() as conn:
            conn.execute(_ENSURE_TABLE_SQL)
        _table_ready = True


def _check_db_rate_limit(bucket_key: str, max_requests: int, window_seconds: int) -> tuple[bool, int, int]:
    """Kiểm tra và tăng bộ đếm atomic trên PostgreSQL (dùng chung cho mọi worker/restart)."""
    _ensure_table()
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(seconds=window_seconds)

    with engine.begin() as conn:
        row = conn.execute(
            _UPSERT_BUCKET_SQL,
            {"bucket_key": bucket_key, "now": now, "cutoff": cutoff},
        ).first()

    count = int(row[0])
    window_start = row[1]
    if window_start.tzinfo is None:
        window_start = window_start.replace(tzinfo=timezone.utc)

    if count > max_requests:
        elapsed = (now - window_start).total_seconds()
        retry_after = max(1, int(window_seconds - elapsed) + 1)
        return False, 0, retry_after

    remaining = max(0, max_requests - count)
    return True, remaining, 0


def _check_memory_rate_limit(bucket_key: str, max_requests: int, window_seconds: int) -> tuple[bool, int, int]:
    """Fallback trong RAM chỉ dùng khi không kết nối được PostgreSQL."""
    now = time.monotonic()
    cutoff = now - window_seconds
    with _lock:
        bucket = _fallback_buckets[bucket_key]
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()
        if len(bucket) >= max_requests:
            retry_after = max(1, int(window_seconds - (now - bucket[0])) + 1)
            return False, 0, retry_after
        bucket.append(now)
        return True, max(0, max_requests - len(bucket)), 0


def reset_rate_limiter() -> None:
    """Xóa toàn bộ bộ đếm rate limit (dùng cho unit test)."""
    with _lock:
        _fallback_buckets.clear()
    try:
        _ensure_table()
        with engine.begin() as conn:
            conn.execute(text("DELETE FROM public.rate_limit_buckets;"))
    except SQLAlchemyError as exc:
        logger.debug("Bỏ qua reset rate_limit_buckets trên DB: %s", exc)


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
        bucket_key = f"{client_ip}:{method}:{path}"

        try:
            allowed, remaining, retry_after = await run_in_threadpool(
                _check_db_rate_limit, bucket_key, max_requests, window_seconds
            )
        except SQLAlchemyError as exc:
            logger.warning("RateLimit fallback sang RAM do lỗi DB: %s", exc)
            allowed, remaining, retry_after = _check_memory_rate_limit(
                bucket_key, max_requests, window_seconds
            )

        if not allowed:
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

        response = await call_next(request)
        response.headers.setdefault("X-RateLimit-Limit", str(max_requests))
        response.headers.setdefault("X-RateLimit-Remaining", str(remaining))
        return response
