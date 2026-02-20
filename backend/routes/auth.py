"""
Authentication endpoints: challenge, login, logout.
"""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from config.database import get_db
from security.auth import get_current_user
from security.session import destroy_session
from services.auth_service import (
    check_login_rate_limit,
    generate_challenge,
    validate_login,
)

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


# --- Request/Response schemas ---

class ChallengeRequest(BaseModel):
    username: str


class ChallengeResponse(BaseModel):
    challenge: str


class LoginRequest(BaseModel):
    username: str
    password: str
    challenge: str


class LoginResponse(BaseModel):
    token: str
    role: str
    username: str
    user_id: str


# --- Endpoints ---

@router.post("/challenge", response_model=ChallengeResponse)
async def request_challenge(body: ChallengeRequest):
    """Step 1 of login: get a one-time challenge nonce."""
    nonce = await generate_challenge(body.username)
    return ChallengeResponse(challenge=nonce)


@router.post("/login", response_model=LoginResponse)
async def login(body: LoginRequest, db: AsyncSession = Depends(get_db)):
    """Step 2 of login: submit credentials with the challenge nonce."""
    # Check rate limit before doing any expensive work
    if await check_login_rate_limit(body.username):
        raise HTTPException(
            status_code=429,
            detail="Too many login attempts. Please wait and try again.",
        )

    result = await validate_login(db, body.username, body.password, body.challenge)
    if not result:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    return LoginResponse(**result)


@router.post("/logout")
async def logout(user: dict = Depends(get_current_user)):
    """Destroy the current session."""
    # The token is embedded in the user dict's source; we need to extract it.
    # Since get_current_user validates the token, we re-extract from the header
    # via a slightly different approach — we pass the token through.
    # For simplicity, we'll add the token to the session data.
    await destroy_session(user.get("_token", ""))
    return {"detail": "Logged out"}
