"""
This file handles friend requests and management. 
Includes checks to prevent spam and self-friending.
"""

import uuid as uuid_mod

from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from config.redis import get_redis
from config.settings import settings
from models.friendship import Friendship
from models.user import User


async def check_friend_request_rate_limit(user_id: str) -> bool:
    """
    Stop people from spamming requests.
    """
    r = get_redis()
    key = f"friend_req:{user_id}"
    count = await r.get(key)
    if count and int(count) >= settings.friend_request_limit:
        return True
    return False


async def record_friend_request(user_id: str):
    """
    Bump the friend request counter for this user.
    """
    r = get_redis()
    key = f"friend_req:{user_id}"
    count = await r.incr(key)
    if count == 1:
        await r.expire(key, settings.friend_request_window_seconds)


async def send_friend_request(
    db: AsyncSession, requester_id: str, addressee_id: str
) -> dict:
    """
    Start a new friend request.
    We check for self-friending and duplicates here.
    """
    # Don't let people friend themselves. It's weird.
    if requester_id == addressee_id:
        raise ValueError("You can't friend yourself.")

    # Does the target user even exist?
    result = await db.execute(
        select(User).where(User.id == addressee_id, User.is_active == True)
    )
    addressee = result.scalar_one_or_none()
    if not addressee:
        raise ValueError("That user doesn't exist.")

    # Check if a request already exists in either direction
    existing = await db.execute(
        select(Friendship).where(
            or_(
                and_(
                    Friendship.requester_id == requester_id,
                    Friendship.addressee_id == addressee_id,
                ),
                and_(
                    Friendship.requester_id == addressee_id,
                    Friendship.addressee_id == requester_id,
                ),
            ),
            Friendship.status.in_(["pending", "accepted"]),
        )
    )
    if existing.scalar_one_or_none():
        raise ValueError("Friendship already exists or is pending.")

    # Create the record
    friendship = Friendship(
        requester_id=uuid_mod.UUID(requester_id),
        addressee_id=uuid_mod.UUID(addressee_id),
        status="pending",
    )
    db.add(friendship)
    await db.flush()

    # Log the action for rate limiting
    await record_friend_request(requester_id)

    return {
        "id": str(friendship.id),
        "requester_id": requester_id,
        "addressee_id": addressee_id,
        "status": "pending",
    }


async def accept_friend_request(
    db: AsyncSession, friendship_id: str, current_user_id: str
) -> dict:
    """
    Accept an incoming request. 
    Checks if you're actually the one who was supposed to receive it.
    """
    result = await db.execute(
        select(Friendship).where(Friendship.id == friendship_id)
    )
    friendship = result.scalar_one_or_none()

    if not friendship:
        raise ValueError("Request not found.")

    # Security check: You can't accept a request sent TO someone else
    if str(friendship.addressee_id) != current_user_id:
        raise ValueError("This request isn't for you.")

    if friendship.status != "pending":
        raise ValueError("This request is already handled.")

    friendship.status = "accepted"
    await db.flush()

    return {
        "id": str(friendship.id),
        "requester_id": str(friendship.requester_id),
        "addressee_id": str(friendship.addressee_id),
        "status": "accepted",
    }


async def reject_friend_request(
    db: AsyncSession, friendship_id: str, current_user_id: str
) -> dict:
    """
    Decline a request. 
    We just set status to 'rejected' so they can't immediately spam it again.
    """
    result = await db.execute(
        select(Friendship).where(Friendship.id == friendship_id)
    )
    friendship = result.scalar_one_or_none()

    if not friendship:
        raise ValueError("Request not found.")

    if str(friendship.addressee_id) != current_user_id:
        raise ValueError("This request isn't for you.")

    if friendship.status != "pending":
        raise ValueError("Already handled.")

    friendship.status = "rejected"
    await db.flush()

    return {"id": str(friendship.id), "status": "rejected"}


async def get_friends(db: AsyncSession, user_id: str) -> list[dict]:
    """
    Grab all the people this user is friends with.
    """
    result = await db.execute(
        select(Friendship).where(
            or_(
                Friendship.requester_id == user_id,
                Friendship.addressee_id == user_id,
            ),
            Friendship.status == "accepted",
        )
    )
    friendships = result.scalars().all()

    friends = []
    for f in friendships:
        # Find the 'other' person in the relationship
        friend_id = (
            str(f.addressee_id)
            if str(f.requester_id) == user_id
            else str(f.requester_id)
        )
        user_result = await db.execute(select(User).where(User.id == friend_id))
        friend_user = user_result.scalar_one_or_none()
        if friend_user:
            friends.append({
                "friendship_id": str(f.id),
                "user_id": str(friend_user.id),
                "username": friend_user.username,
                "display_name": friend_user.display_name,
                "is_active": friend_user.is_active,
            })

    return friends


async def get_pending_requests(db: AsyncSession, user_id: str) -> list[dict]:
    """
    See who is waiting for this user to accept them.
    """
    result = await db.execute(
        select(Friendship).where(
            Friendship.addressee_id == user_id,
            Friendship.status == "pending",
        )
    )
    friendships = result.scalars().all()

    requests = []
    for f in friendships:
        user_result = await db.execute(
            select(User).where(User.id == f.requester_id)
        )
        requester = user_result.scalar_one_or_none()
        if requester:
            requests.append({
                "friendship_id": str(f.id),
                "user_id": str(requester.id),
                "username": requester.username,
                "display_name": requester.display_name,
            })

    return requests


async def are_friends(db: AsyncSession, user_id_1: str, user_id_2: str) -> bool:
    """
    Simple check to see if two users are already friends.
    """
    result = await db.execute(
        select(Friendship).where(
            or_(
                and_(
                    Friendship.requester_id == user_id_1,
                    Friendship.addressee_id == user_id_2,
                ),
                and_(
                    Friendship.requester_id == user_id_2,
                    Friendship.addressee_id == user_id_1,
                ),
            ),
            Friendship.status == "accepted",
        )
    )
    return result.scalar_one_or_none() is not None
