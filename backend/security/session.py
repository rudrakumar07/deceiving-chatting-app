"""
Redis-based session management.
Sessions live only in Redis (RAM) — never in cookies or browser storage.
A page refresh loses the token, which is the intended security behavior.
"""

import uuid

from config.redis import get_redis
from config.settings import settings


async def create_session(user_id: str, role: str, username: str) -> str:
    """
    Create a new session token and store it in Redis.
    Enforces single-session-per-user by destroying any existing session first.
    """
    r = get_redis()

    # Destroy any existing session for this user (single session enforcement)
    existing_token = await r.get(f"user_session:{user_id}")
    if existing_token:
        await r.delete(f"session:{existing_token}")

    token = str(uuid.uuid4())
    session_key = f"session:{token}"
    ttl = settings.session_ttl_seconds

    await r.hset(session_key, mapping={
        "user_id": user_id,
        "role": role,
        "username": username,
    })
    await r.expire(session_key, ttl)

    # Track which token belongs to this user (for session destruction by user_id)
    user_key = f"user_session:{user_id}"
    await r.set(user_key, token, ex=ttl)

    return token


async def validate_session(token: str) -> dict | None:
    """
    Look up a session token in Redis.
    Returns session dict (user_id, role, username) or None if expired/invalid.
    """
    r = get_redis()
    data = await r.hgetall(f"session:{token}")
    if not data:
        return None
    return data


async def destroy_session(token: str):
    """Remove a session from Redis. Also cleans up the user→token mapping."""
    r = get_redis()
    data = await r.hgetall(f"session:{token}")
    if data and "user_id" in data:
        await r.delete(f"user_session:{data['user_id']}")
    await r.delete(f"session:{token}")


async def destroy_user_sessions(user_id: str):
    """Destroy all sessions for a given user (used when admin deactivates a user)."""
    r = get_redis()
    token = await r.get(f"user_session:{user_id}")
    if token:
        await r.delete(f"session:{token}")
    await r.delete(f"user_session:{user_id}")
