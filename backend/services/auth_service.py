"""
This is where all the logic for logging in and out happens.
We use a challenge-response system to keep things secure.
"""

import logging
import secrets

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from config.redis import get_redis
from config.settings import settings
from models.user import User
from security.password import verify_password
from security.session import create_session

logger = logging.getLogger(__name__)


async def generate_challenge(username: str) -> str:
    """
    Step 1: Create a random nonce for the user to 'sign'.
    This kills replay attacks dead.
    """
    r = get_redis()
    nonce = secrets.token_hex(32)
    
    # Store it in Redis for a few seconds. If they don't log in fast, it dies.
    await r.set(
        f"challenge:{username}",
        nonce,
        ex=settings.challenge_ttl_seconds,
    )
    return nonce


async def check_login_rate_limit(username: str) -> bool:
    """
    Check if someone is trying to brute force this account.
    """
    r = get_redis()
    key = f"login_attempts:{username}"
    attempts = await r.get(key)

    if attempts and int(attempts) >= settings.login_max_attempts:
        return True
    return False


async def record_login_attempt(username: str):
    """
    Someone failed a login. Bump their strike counter in Redis.
    """
    r = get_redis()
    key = f"login_attempts:{username}"
    count = await r.incr(key)
    if count == 1:
        # First strike starts the clock
        await r.expire(key, settings.login_window_seconds)


async def validate_login(
    db: AsyncSession,
    username: str,
    password: str,
    challenge: str,
) -> dict | None:
    """
    Step 2: Actually check their credentials and the nonce.
    """
    r = get_redis()

    # Did they use the right challenge nonce?
    stored_challenge = await r.get(f"challenge:{username}")
    if not stored_challenge or stored_challenge != challenge:
        return None

    # Kill the nonce immediately so it can't be used twice
    await r.delete(f"challenge:{username}")

    # Grab the user from the DB
    result = await db.execute(select(User).where(User.username == username))
    user = result.scalar_one_or_none()

    if not user:
        await record_login_attempt(username)
        return None

    # Is the account even enabled?
    if not user.is_active:
        return None

    # Check the password hash
    if not verify_password(password, user.password_hash):
        await record_login_attempt(username)
        return None

    # Everything looks good. Create a session and send it back.
    user_id = str(user.id)
    token = await create_session(user_id, user.role, user.username)

    return {
        "token": token,
        "role": user.role,
        "username": user.username,
        "user_id": user_id,
    }
