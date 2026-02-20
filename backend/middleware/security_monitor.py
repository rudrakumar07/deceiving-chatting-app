"""
This middleware acts like a basic fire alarm for the app. 
It watches for sketchy requests and high error rates to trigger an auto-lockdown.
"""

import logging
import re
import time

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

from config.redis import get_redis
from config.settings import settings

logger = logging.getLogger(__name__)

# These are patterns we REALLY don't want to see in the URLs
SUSPICIOUS_PATTERNS = [
    r"(?i)union\s+select", # SQL Injection
    r"(?i)drop\s+table",   # SQL Injection
    r"(?i)<script>",       # XSS
    r"(?i)javascript:",    # XSS
    r"(?i)\.\./\.\./",     # Path Traversal
    r"(?i)/etc/passwd",    # Path Traversal
    r"(?i)1=1",            # Generic injection logic
]

COMPILED_PATTERNS = [re.compile(p) for p in SUSPICIOUS_PATTERNS]


class SecurityMonitorMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        r = get_redis()
        
        # If we're already locked down, just skip the checks
        if await r.get("lockdown:active") == "1":
            return await call_next(request)

        # Start with 0 strikes
        strike_count = 0
        
        # 1. Look for bad stuff in the query parameters
        query_string = str(request.url.query)
        for pattern in COMPILED_PATTERNS:
            if pattern.search(query_string):
                logger.warning(f"Attack detected in query from {request.client.host}!")
                strike_count += 5 # Massive penalty for known attack patterns
                break

        # 2. Look for bad stuff in the request body (if it's not a huge file)
        # We only check small-ish JSON/Text bodies to avoid performance hits or stream issues.
        content_type = request.headers.get("content-type", "")
        if "application/json" in content_type or "text/" in content_type:
            try:
                # We need to receive the body and then 'reset' it so the app can read it again.
                body = await request.body()
                body_str = body.decode("utf-8", errors="ignore")
                
                # Check for patterns in the body
                for pattern in COMPILED_PATTERNS:
                    if pattern.search(body_str):
                        logger.warning(f"Attack detected in body from {request.client.host}!")
                        strike_count += 5
                        break

                # Re-wrap the body so subsequent middleware/routes can read it
                async def receive():
                    return {"type": "http.request", "body": body}
                request._receive = receive
            except Exception:
                # If we can't read the body for some reason, just carry on
                pass

        # Let the request finish and see what happens
        response = await call_next(request)

        # Monitor the response status - high failure rates are suspicious
        if response.status_code >= 400:
            if response.status_code == 404:
                strike_count += 1  # Probably someone scanning for hidden files
            elif response.status_code in (401, 403):
                strike_count += 2  # Brute force attempt on auth
            elif response.status_code >= 500:
                strike_count += 1  # Server crashes might mean someone broke something

        # If we got any strikes, log it in Redis
        if strike_count > 0:
            # We use a 1-minute window bucket for global strikes
            bucket = int(time.time()) // 60
            key = f"threat_level:{bucket}"
            
            # Increment the threat level
            new_level = await r.incrby(key, strike_count)
            
            # Make sure this key disappears after 2 mins so we don't leak memory
            if new_level == strike_count:
                await r.expire(key, 120)

            # Did we hit the limit? Trigger the panic button.
            if new_level >= settings.lockdown_trigger_threshold:
                logger.critical("SYSTEM UNDER ATTACK! LOCKING DOWN EVERYTHING.")
                await r.set("lockdown:active", "1", ex=settings.lockdown_duration_seconds)

        return response
