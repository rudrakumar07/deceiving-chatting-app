"""
User-related business logic.
"""

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from config.settings import settings
from models.user import User


async def search_users(db: AsyncSession, query: str, current_user_id: str) -> list[dict]:
    """
    Search users by username prefix match.
    Excludes the current user from results.
    Limited to prevent enumeration.
    """
    result = await db.execute(
        select(User)
        .where(
            User.username.ilike(f"{query}%"),
            User.id != current_user_id,
            User.is_active == True,
            User.role == "user",
        )
        .limit(settings.user_search_max_results)
    )
    users = result.scalars().all()

    return [
        {
            "id": str(u.id),
            "username": u.username,
            "display_name": u.display_name,
        }
        for u in users
    ]


async def get_user_by_id(db: AsyncSession, user_id: str) -> User | None:
    """Look up a user by their UUID."""
    result = await db.execute(select(User).where(User.id == user_id))
    return result.scalar_one_or_none()


async def get_user_count(db: AsyncSession) -> int:
    """Get total count of users."""
    result = await db.execute(select(func.count()).select_from(User))
    return result.scalar_one()
