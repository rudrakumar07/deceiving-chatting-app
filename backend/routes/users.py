"""
User endpoints: profile and search.
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from config.database import get_db
from security.auth import get_current_user
from services.user_service import search_users

router = APIRouter(prefix="/api/v1/users", tags=["users"])


@router.get("/me")
async def get_profile(user: dict = Depends(get_current_user)):
    """Return the current user's basic profile info."""
    return {
        "user_id": user["user_id"],
        "username": user["username"],
        "role": user["role"],
    }


@router.get("/search")
async def search(
    q: str = Query(..., min_length=2, max_length=32),
    user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Search for users by username prefix.
    Requires at least 2 characters to prevent broad enumeration.
    """
    results = await search_users(db, q, user["user_id"])
    return results
