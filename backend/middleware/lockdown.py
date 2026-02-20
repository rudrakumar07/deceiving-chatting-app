"""
This middleware is the actual 'Gatekeeper'. 
If the lockdown flag is set in Redis, it blocks every single request 
except for the basic news page and the admin unlock path.
"""

import logging

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

from config.redis import get_redis

logger = logging.getLogger(__name__)

# These are the only things allowed during a lockdown
ALLOWED_PREFIXES = (
    "/api/v1/articles", # People can still read news
    "/api/v1/health",    # Monitoring needs to stay up
    "/assets/",          # Need images/fonts for the news page
)

# Files for the main news page
ALLOWED_FILES = (
    "/",
    "/index.html",
    "/css/newspaper.css",
    "/css/themes.css",
    "/js/newspaper.js",
    "/js/api.js",
    "/js/theme.js",
)

# The 'Panic Room' - Admin path to turn off lockdown
LOCKDOWN_TOGGLE_PATH = "/api/v1/admin/lockdown"


class LockdownMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        r = get_redis()
        # Check the global lockdown switch
        lockdown_active = await r.get("lockdown:active")

        if lockdown_active == "1":
            path = request.url.path

            # 1. Let the admin unlock path through (Auth check happens at route level)
            if path == LOCKDOWN_TOGGLE_PATH:
                return await call_next(request)

            # 2. Let the main news site stay up
            if path in ALLOWED_FILES:
                return await call_next(request)
                
            if any(path.startswith(prefix) for prefix in ALLOWED_PREFIXES):
                return await call_next(request)

            # 3. Block everything else with a friendly 'GTFO' message
            if path.endswith(("admin.html", "chat.html", "login.html")):
                 return JSONResponse(
                    status_code=503,
                    content={"detail": "System Lockdown: Access restricted to news only."},
                )

            # Block chat sockets too
            if path.startswith("/ws/"):
                return JSONResponse(
                    status_code=503,
                    content={"detail": "Service unavailable"},
                )

            # Blanket block for API routes and hidden static files
            return JSONResponse(
                status_code=503,
                content={"detail": "System Lockdown: Access restricted to news only."},
            )

        # No lockdown? Just carry on as normal.
        return await call_next(request)
