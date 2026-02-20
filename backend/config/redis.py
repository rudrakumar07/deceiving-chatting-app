"""
Redis connection pool and helper functions.
Used for sessions, rate limiting, lockdown flag, and traffic queue.
"""

import redis.asyncio as redis

from config.settings import settings

# Global connection pool — initialized at app startup
pool: redis.Redis | None = None


async def init_redis():
    """Create the Redis connection pool. Called once at app startup."""
    global pool
    pool = redis.from_url(settings.redis_url, decode_responses=True)


async def close_redis():
    """Close the Redis connection pool. Called at app shutdown."""
    global pool
    if pool:
        await pool.close()
        pool = None


def get_redis() -> redis.Redis:
    """Return the Redis connection pool. Raises if not initialized."""
    if pool is None:
        raise RuntimeError("Redis not initialized. Call init_redis() first.")
    return pool
