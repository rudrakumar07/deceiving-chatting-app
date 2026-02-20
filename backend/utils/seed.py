"""
Database seeding: creates default admin user on first run.
"""

import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from config.settings import settings
from models.user import User
from security.password import hash_password

logger = logging.getLogger(__name__)


async def seed_admin_user(db: AsyncSession):
    """Create the default admin user if no admin exists yet."""
    result = await db.execute(select(User).where(User.role == "admin").limit(1))
    existing_admin = result.scalar_one_or_none()

    if existing_admin:
        logger.info("Admin user already exists, skipping seed.")
        return

    admin = User(
        username=settings.default_admin_username,
        display_name="Administrator",
        password_hash=hash_password(settings.default_admin_password),
        role="admin",
        is_active=True,
    )
    db.add(admin)
    await db.commit()
    logger.info("Default admin user created: %s", settings.default_admin_username)
