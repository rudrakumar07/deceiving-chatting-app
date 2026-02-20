"""
Redis-based rate limiter using a sliding window counter.
Second layer of defense after Nginx rate limiting.
"""

import time

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

from config.redis import get_redis
from config.settings import settings


# Paths that bypass rate limiting (static assets, health check)
_RATE_LIMIT_SKIP_PREFIXES = ("/css/", "/js/", "/assets/", "/favicon")


class RateLimitMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        # Skip rate limiting for static assets
        path = request.url.path
        if path.endswith((".html", ".css", ".js", ".png", ".jpg", ".ico", ".svg", ".woff2")):
            return await call_next(request)
        if path.startswith(_RATE_LIMIT_SKIP_PREFIXES):
            return await call_next(request)

        # Use X-Real-IP from Nginx, fall back to direct client IP
        client_ip = request.headers.get("x-real-ip", request.client.host)
        r = get_redis()

        window = 60  # 1-minute window
        max_requests = settings.rate_limit_per_minute
        now = int(time.time())
        window_key = f"ratelimit:{client_ip}:{now // window}"

        current = await r.incr(window_key)

        # Set expiry on first request in this window
        if current == 1:
            await r.expire(window_key, window)

        if current > max_requests:
            return JSONResponse(
                status_code=429,
                content={"detail": "Too many requests. Please slow down."},
                headers={"Retry-After": str(window)},
            )

        response = await call_next(request)
        return response
