"""
FastAPI dependencies for authentication and authorization.
Used via Depends() in route handlers.
"""

from fastapi import Depends, Header, HTTPException

from security.session import validate_session


async def get_current_user(authorization: str = Header(None)) -> dict:
    """
    Extract and validate the Bearer token from the Authorization header.
    Returns the session dict with user_id, role, username.
    """
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Not authenticated")

    token = authorization[7:]  # Strip "Bearer " prefix
    session = await validate_session(token)

    if not session:
        raise HTTPException(status_code=401, detail="Session expired or invalid")

    # Include the token so logout can destroy the correct session
    session["_token"] = token
    return session


async def require_admin(user: dict = Depends(get_current_user)) -> dict:
    """
    Dependency that ensures the current user has admin role.
    Must be used after get_current_user in the dependency chain.
    """
    if user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    return user
