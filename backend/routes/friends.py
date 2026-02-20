"""
Friend endpoints: request, accept, reject, list.
"""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from config.database import get_db
from security.auth import get_current_user
from services.friend_service import (
    accept_friend_request,
    check_friend_request_rate_limit,
    get_friends,
    get_pending_requests,
    reject_friend_request,
    send_friend_request,
)

router = APIRouter(prefix="/api/v1/friends", tags=["friends"])


class FriendRequestBody(BaseModel):
    user_id: str


class FriendActionBody(BaseModel):
    friendship_id: str


@router.post("/request")
async def request_friend(
    body: FriendRequestBody,
    user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Send a friend request to another user."""
    if await check_friend_request_rate_limit(user["user_id"]):
        raise HTTPException(
            status_code=429,
            detail="Too many friend requests. Please wait.",
        )

    try:
        result = await send_friend_request(db, user["user_id"], body.user_id)
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/accept")
async def accept_request(
    body: FriendActionBody,
    user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Accept a pending friend request."""
    try:
        result = await accept_friend_request(db, body.friendship_id, user["user_id"])
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/reject")
async def reject_request(
    body: FriendActionBody,
    user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Reject a pending friend request."""
    try:
        result = await reject_friend_request(db, body.friendship_id, user["user_id"])
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("")
async def list_friends(
    user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List all accepted friends."""
    return await get_friends(db, user["user_id"])


@router.get("/pending")
async def list_pending(
    user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List incoming pending friend requests."""
    return await get_pending_requests(db, user["user_id"])
