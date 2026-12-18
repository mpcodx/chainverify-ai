"""Redis-backed rate limiting middleware with in-memory fallback."""

import time
from collections import defaultdict, deque

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from app.core.config import get_settings


class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, requests_per_minute: int | None = None) -> None:
        super().__init__(app)
        self._limit = requests_per_minute or get_settings().rate_limit_requests_per_minute
        self._window_seconds = 60
        self._buckets: dict[str, deque[float]] = defaultdict(deque)
        self._redis = None
        self._redis_checked = False

    def _get_redis(self):
        if self._redis_checked:
            return self._redis
        self._redis_checked = True
        settings = get_settings()
        if settings.app_env == "testing":
            return None
        try:
            import redis

            client = redis.Redis.from_url(settings.redis_url, socket_connect_timeout=0.5)
            client.ping()
            self._redis = client
        except Exception:
            self._redis = None
        return self._redis

    def _check_memory(self, key: str) -> tuple[bool, int]:
        now = time.monotonic()
        bucket = self._buckets[key]
        cutoff = now - self._window_seconds
        while bucket and bucket[0] < cutoff:
            bucket.popleft()
        if len(bucket) >= self._limit:
            return False, 0
        bucket.append(now)
        return True, max(0, self._limit - len(bucket))

    def _check_redis(self, client, key: str) -> tuple[bool, int]:
        window_key = f"rl:{key}:{int(time.time() // self._window_seconds)}"
        count = client.incr(window_key)
        if count == 1:
            client.expire(window_key, self._window_seconds)
        remaining = max(0, self._limit - int(count))
        return int(count) <= self._limit, remaining

    async def dispatch(self, request: Request, call_next) -> Response:
        if request.url.path.endswith("/health") or request.url.path.endswith("/health/ready"):
            return await call_next(request)

        client_ip = request.client.host if request.client else "unknown"
        key = f"{client_ip}:{request.url.path}"
        redis_client = self._get_redis()
        if redis_client is not None:
            try:
                allowed, remaining = self._check_redis(redis_client, key)
            except Exception:
                allowed, remaining = self._check_memory(key)
        else:
            allowed, remaining = self._check_memory(key)

        if not allowed:
            return JSONResponse(
                status_code=429,
                content={
                    "error": {
                        "code": "RATE_LIMIT_EXCEEDED",
                        "message": "Too many requests. Please slow down and try again.",
                        "details": {"limit_per_minute": self._limit},
                    }
                },
                headers={"Retry-After": "60"},
            )

        response = await call_next(request)
        response.headers["X-RateLimit-Limit"] = str(self._limit)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        return response
