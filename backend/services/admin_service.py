"""
Admin business logic and audit logging.
"""

import uuid as uuid_mod

from sqlalchemy import delete, select, func
from sqlalchemy.ext.asyncio import AsyncSession

from models.admin_log import AdminLog
from models.friendship import Friendship
from models.user import User
from security.password import hash_password
from security.session import destroy_user_sessions


async def log_admin_action(
    db: AsyncSession,
    admin_id: str,
    action: str,
    target_type: str = None,
    target_id: str = None,
    details: dict = None,
):
    """Record an admin action for audit trail."""
    log = AdminLog(
        admin_id=uuid_mod.UUID(admin_id),
        action=action,
        target_type=target_type,
        target_id=uuid_mod.UUID(target_id) if target_id else None,
        details=details,
    )
    db.add(log)


async def create_user(
    db: AsyncSession,
    admin_id: str,
    username: str,
    password: str,
    display_name: str,
    role: str = "user",
) -> dict:
    """Create a new user. Only callable by admin."""
    # Check for duplicate username
    existing = await db.execute(select(User).where(User.username == username))
    if existing.scalar_one_or_none():
        raise ValueError("Username already exists")

    user = User(
        username=username,
        display_name=display_name,
        password_hash=hash_password(password),
        role=role,
        is_active=True,
    )
    db.add(user)
    await db.flush()

    await log_admin_action(
        db, admin_id, "create_user", "user", str(user.id),
        {"username": username, "role": role},
    )

    return {
        "id": str(user.id),
        "username": user.username,
        "display_name": user.display_name,
        "role": user.role,
        "is_active": user.is_active,
    }


async def list_users(
    db: AsyncSession, page: int = 1, per_page: int = 50
) -> dict:
    """List all users with pagination."""
    offset = (page - 1) * per_page

    total_result = await db.execute(select(func.count()).select_from(User))
    total = total_result.scalar_one()

    result = await db.execute(
        select(User)
        .order_by(User.created_at.desc())
        .offset(offset)
        .limit(per_page)
    )
    users = result.scalars().all()

    return {
        "total": total,
        "page": page,
        "per_page": per_page,
        "users": [
            {
                "id": str(u.id),
                "username": u.username,
                "display_name": u.display_name,
                "role": u.role,
                "is_active": u.is_active,
                "created_at": u.created_at.isoformat(),
            }
            for u in users
        ],
    }


async def update_user(
    db: AsyncSession,
    admin_id: str,
    user_id: str,
    display_name: str = None,
    is_active: bool = None,
    new_password: str = None,
) -> dict:
    """Update a user's profile. Deactivating a user destroys their sessions."""
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise ValueError("User not found")

    changes = {}
    if display_name is not None:
        user.display_name = display_name
        changes["display_name"] = display_name

    if is_active is not None:
        user.is_active = is_active
        changes["is_active"] = is_active
        # Kick the user off if deactivated
        if not is_active:
            await destroy_user_sessions(user_id)

    if new_password is not None:
        user.password_hash = hash_password(new_password)
        changes["password_reset"] = True
        # Force re-login after password change
        await destroy_user_sessions(user_id)

    await db.flush()

    await log_admin_action(
        db, admin_id, "update_user", "user", user_id, changes,
    )

    return {
        "id": str(user.id),
        "username": user.username,
        "display_name": user.display_name,
        "role": user.role,
        "is_active": user.is_active,
    }


async def delete_user(db: AsyncSession, admin_id: str, user_id: str) -> dict:
    """Delete a user and destroy their sessions."""
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise ValueError("User not found")

    # Prevent deleting yourself
    if admin_id == user_id:
        raise ValueError("Cannot delete your own account")

    username = user.username
    await destroy_user_sessions(user_id)
    await db.delete(user)
    await db.flush()

    await log_admin_action(
        db, admin_id, "delete_user", "user", user_id,
        {"username": username},
    )

    return {"detail": f"User '{username}' deleted"}


async def remove_friendship(
    db: AsyncSession, admin_id: str, friendship_id: str
) -> dict:
    """Admin removal of a friendship."""
    result = await db.execute(
        select(Friendship).where(Friendship.id == friendship_id)
    )
    friendship = result.scalar_one_or_none()
    if not friendship:
        raise ValueError("Friendship not found")

    await db.delete(friendship)
    await db.flush()

    await log_admin_action(
        db, admin_id, "remove_friendship", "friendship", friendship_id,
        {
            "requester_id": str(friendship.requester_id),
            "addressee_id": str(friendship.addressee_id),
        },
    )

    return {"detail": "Friendship removed"}


async def get_admin_logs(
    db: AsyncSession, page: int = 1, per_page: int = 50
) -> dict:
    """Retrieve paginated admin action logs."""
    offset = (page - 1) * per_page

    total_result = await db.execute(
        select(func.count()).select_from(AdminLog)
    )
    total = total_result.scalar_one()

    result = await db.execute(
        select(AdminLog)
        .order_by(AdminLog.created_at.desc())
        .offset(offset)
        .limit(per_page)
    )
    logs = result.scalars().all()

    return {
        "total": total,
        "page": page,
        "per_page": per_page,
        "logs": [
            {
                "id": str(log.id),
                "admin_id": str(log.admin_id),
                "action": log.action,
                "target_type": log.target_type,
                "target_id": str(log.target_id) if log.target_id else None,
                "details": log.details,
                "created_at": log.created_at.isoformat(),
            }
            for log in logs
        ],
    }
