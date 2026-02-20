"""
Named constants used across the backend.
Centralizes magic numbers so they're easy to find and change.
Settings that vary by environment should go in config/settings.py instead.
"""

# --- HTTP Status Codes (for readability in middleware) ---
HTTP_401_UNAUTHORIZED = 401
HTTP_403_FORBIDDEN = 403
HTTP_429_TOO_MANY_REQUESTS = 429
HTTP_503_SERVICE_UNAVAILABLE = 503

# --- Redis Key Prefixes ---
REDIS_SESSION_PREFIX = "session:"
REDIS_USER_SESSION_PREFIX = "user_session:"
REDIS_CHALLENGE_PREFIX = "challenge:"
REDIS_LOGIN_ATTEMPTS_PREFIX = "login_attempts:"
REDIS_RATE_LIMIT_PREFIX = "ratelimit:"
REDIS_FRIEND_REQ_PREFIX = "friend_req:"
REDIS_LOCKDOWN_KEY = "lockdown:active"
REDIS_TRAFFIC_COUNT_KEY = "traffic:active_count"

# --- WebSocket Close Codes ---
WS_CLOSE_AUTH_REQUIRED = 4001
WS_CLOSE_REPLACED = 4002
WS_CLOSE_LOCKDOWN = 4003

# --- Friendship Statuses ---
FRIENDSHIP_PENDING = "pending"
FRIENDSHIP_ACCEPTED = "accepted"
FRIENDSHIP_REJECTED = "rejected"

# --- User Roles ---
ROLE_ADMIN = "admin"
ROLE_USER = "user"
