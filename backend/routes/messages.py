"""
REST endpoints for message history.
WebSocket handles real-time; this handles loading past messages.
"""

import uuid
import os
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession

from config.database import get_db
from config.settings import settings
from security.auth import get_current_user
from services.friend_service import are_friends
from services.message_service import get_message_history

router = APIRouter(prefix="/api/v1/messages", tags=["messages"])

# Define upload directory
UPLOAD_DIR = Path(__file__).resolve().parent.parent / "static" / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


@router.post("/upload")
async def upload_file(
    file: UploadFile = File(...),
    user: dict = Depends(get_current_user),
):
    """
    Upload a file for use in a chat message.
    Returns the public URL of the uploaded file.
    Includes strict validation to prevent malicious execution.
    """
    from config.redis import get_redis
    r = get_redis()
    
    # 1. Fetch dynamic settings from Redis or fallback to config
    max_size_mb = await r.get("settings:max_upload_size_mb")
    if max_size_mb:
        max_size_mb = int(max_size_mb)
    else:
        max_size_mb = settings.max_upload_size_mb

    allowed_exts = await r.get("settings:allowed_extensions")
    if allowed_exts:
        import json
        allowed_exts = json.loads(allowed_exts)
    else:
        allowed_exts = settings.allowed_extensions

    # 2. Validate file extension
    ext = Path(file.filename).suffix.lower()
    if ext not in allowed_exts:
        raise HTTPException(
            status_code=400,
            detail=f"File type not allowed. Supported: {', '.join(allowed_exts)}"
        )

    # 3. Create unique filename
    new_filename = f"{uuid.uuid4()}{ext}"
    file_path = UPLOAD_DIR / new_filename

    # 4. Read and save content (with size check)
    try:
        content = await file.read()
        
        # Check size (MB to bytes)
        if len(content) > max_size_mb * 1024 * 1024:
            raise HTTPException(
                status_code=413,
                detail=f"File too large. Maximum size is {max_size_mb}MB"
            )

        file_path.write_bytes(content)
        
        # 5. Enforce non-executable permissions (0o644 = rw-r--r--)
        # This prevents the file from ever being "executed" even if misconfigured.
        os.chmod(file_path, 0o644)
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save file: {str(e)}")

    # Return URL
    return {"url": f"/uploads/{new_filename}"}


@router.get("/{friend_id}")
async def get_history(
    friend_id: str,
    before: datetime | None = Query(None),
    limit: int = Query(50, ge=1, le=100),
    user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get message history with a friend.
    Returns messages newest-first with cursor-based pagination.
    """
    # Verify friendship before allowing access to messages
    if not await are_friends(db, user["user_id"], friend_id):
        raise HTTPException(status_code=403, detail="Not friends with this user")

    messages = await get_message_history(
        db, user["user_id"], friend_id, before=before, limit=limit
    )
    return messages
