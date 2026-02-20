"""
Admin endpoints: user CRUD, logs, friendship management, lockdown toggle.
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from config.database import get_db
from config.redis import get_redis
from security.auth import require_admin
from services.admin_service import (
    create_user,
    delete_user,
    get_admin_logs,
    list_users,
    log_admin_action,
    remove_friendship,
    update_user,
)

router = APIRouter(prefix="/api/v1/admin", tags=["admin"])


# --- Request schemas ---

class CreateUserRequest(BaseModel):
    username: str
    password: str
    display_name: str
    role: str = "user"


class UpdateUserRequest(BaseModel):
    display_name: str | None = None
    is_active: bool | None = None
    new_password: str | None = None


class LockdownRequest(BaseModel):
    active: bool


class SettingsUpdateRequest(BaseModel):
    max_upload_size_mb: int | None = None
    allowed_extensions: list[str] | None = None


# --- Endpoints ---

@router.get("/settings")
async def admin_get_settings(
    admin: dict = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """View current dynamic settings. Admin only."""
    r = get_redis()
    
    # Get from redis, fallback to config/settings.py
    max_size = await r.get("settings:max_upload_size_mb")
    if max_size:
        max_size = int(max_size)
    else:
        from config.settings import settings
        max_size = settings.max_upload_size_mb

    exts_raw = await r.get("settings:allowed_extensions")
    if exts_raw:
        import json
        exts = json.loads(exts_raw)
    else:
        from config.settings import settings
        exts = settings.allowed_extensions

    return {
        "max_upload_size_mb": max_size,
        "allowed_extensions": exts,
    }


@router.post("/settings")
async def admin_update_settings(
    body: SettingsUpdateRequest,
    admin: dict = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Update dynamic system settings. Admin only."""
    r = get_redis()
    
    updated = {}
    
    if body.max_upload_size_mb is not None:
        if body.max_upload_size_mb < 1 or body.max_upload_size_mb > 100:
            raise HTTPException(status_code=400, detail="Max upload size must be between 1 and 100 MB")
        await r.set("settings:max_upload_size_mb", str(body.max_upload_size_mb))
        updated["max_upload_size_mb"] = body.max_upload_size_mb

    if body.allowed_extensions is not None:
        # Strict validation: Only allow a specific set of safe, non-executable extensions.
        # This prevents an admin from accidentally (or maliciously) allowing .html, .exe, etc.
        safe_extensions = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".pdf", ".txt", ".docx", ".zip"}
        forbidden = [ext for ext in body.allowed_extensions if ext not in safe_extensions]
        if forbidden:
            raise HTTPException(
                status_code=400, 
                detail=f"Forbidden extensions: {', '.join(forbidden)}. Only standard media/doc types allowed."
            )
        
        import json
        await r.set("settings:allowed_extensions", json.dumps(body.allowed_extensions))
        updated["allowed_extensions"] = body.allowed_extensions

    if updated:
        await log_admin_action(
            db, admin["user_id"], "update_settings", "system",
            details=updated,
        )

    return {"detail": "Settings updated", "updated": updated}


@router.post("/lockdown")

@router.post("/users")
async def admin_create_user(
    body: CreateUserRequest,
    admin: dict = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Create a new user. Admin only."""
    if body.role not in ("user", "admin"):
        raise HTTPException(status_code=400, detail="Role must be 'user' or 'admin'")

    try:
        result = await create_user(
            db, admin["user_id"],
            body.username, body.password, body.display_name, body.role,
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/users")
async def admin_list_users(
    page: int = Query(1, ge=1),
    per_page: int = Query(50, ge=1, le=100),
    admin: dict = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """List all users with pagination. Admin only."""
    return await list_users(db, page, per_page)


@router.put("/users/{user_id}")
async def admin_update_user(
    user_id: str,
    body: UpdateUserRequest,
    admin: dict = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Update a user's profile or status. Admin only."""
    try:
        result = await update_user(
            db, admin["user_id"], user_id,
            body.display_name, body.is_active, body.new_password,
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/users/{user_id}")
async def admin_delete_user(
    user_id: str,
    admin: dict = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Delete a user. Admin only."""
    try:
        return await delete_user(db, admin["user_id"], user_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/logs")
async def admin_get_logs(
    page: int = Query(1, ge=1),
    per_page: int = Query(50, ge=1, le=100),
    admin: dict = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """View admin action logs. Admin only."""
    return await get_admin_logs(db, page, per_page)


@router.delete("/friendships/{friendship_id}")
async def admin_remove_friendship(
    friendship_id: str,
    admin: dict = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Remove a friendship. Admin only."""
    try:
        return await remove_friendship(db, admin["user_id"], friendship_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/lockdown")
async def admin_toggle_lockdown(
    body: LockdownRequest,
    admin: dict = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Toggle breach lockdown mode. Admin only."""
    r = get_redis()

    if body.active:
        await r.set("lockdown:active", "1")
    else:
        await r.delete("lockdown:active")

    await log_admin_action(
        db, admin["user_id"], "toggle_lockdown", "system",
        details={"active": body.active},
    )

    status = "activated" if body.active else "deactivated"
    return {"detail": f"Lockdown {status}"}
