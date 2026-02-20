"""
WebSocket chat handler: connection lifecycle, message routing, offline delivery.
"""

import asyncio
import json
import logging

from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect

from config.database import async_session
from config.redis import get_redis
from config.settings import settings
from security.session import validate_session
from services.friend_service import are_friends
from services.message_service import (
    get_undelivered_messages,
    mark_messages_delivered,
    store_message,
)
from websocket.manager import manager

logger = logging.getLogger(__name__)

router = APIRouter()

HEARTBEAT_TIMEOUT = 90  # seconds without a ping before we close


@router.websocket("/ws/chat")
async def websocket_chat(websocket: WebSocket, token: str = Query(...)):
    """Main WebSocket endpoint for real-time chat."""

    # --- Check lockdown before accepting ---
    r = get_redis()
    if await r.get("lockdown:active") == "1":
        await websocket.close(code=4003, reason="Service unavailable")
        return

    # --- Validate session token ---
    session = await validate_session(token)
    if not session:
        await websocket.close(code=4001, reason="Authentication required")
        return

    user_id = session["user_id"]
    username = session["username"]

    # --- Connect ---
    await manager.connect(user_id, websocket)

    # --- Deliver any pending offline messages ---
    await deliver_offline_messages(user_id)

    # --- Message loop ---
    try:
        last_ping = asyncio.get_event_loop().time()

        while True:
            try:
                raw = await asyncio.wait_for(
                    websocket.receive_text(),
                    timeout=HEARTBEAT_TIMEOUT,
                )
            except asyncio.TimeoutError:
                # No message received within heartbeat window
                logger.info("Heartbeat timeout for user %s", user_id)
                break

            try:
                data = json.loads(raw)
            except json.JSONDecodeError:
                await websocket.send_json({
                    "type": "error",
                    "code": "invalid_json",
                    "detail": "Message must be valid JSON",
                })
                continue

            msg_type = data.get("type")

            if msg_type == "ping":
                last_ping = asyncio.get_event_loop().time()
                await websocket.send_json({"type": "pong"})

            elif msg_type == "send_message":
                await handle_send_message(data, user_id, username, websocket)

            else:
                await websocket.send_json({
                    "type": "error",
                    "code": "unknown_type",
                    "detail": f"Unknown message type: {msg_type}",
                })

    except WebSocketDisconnect:
        pass
    except Exception as e:
        logger.error("WebSocket error for user %s: %s", user_id, e)
    finally:
        manager.disconnect(user_id)


async def handle_send_message(
    data: dict, sender_id: str, sender_username: str, websocket: WebSocket
):
    """
    Process an incoming chat message.
    Validates friendship, stores in DB, and delivers to recipient if online.
    """
    receiver_id = data.get("to")
    content = data.get("content", "").strip()
    message_type = data.get("message_type", "text")
    file_url = data.get("file_url")

    # --- Input validation ---
    if not receiver_id:
        await websocket.send_json({
            "type": "error",
            "code": "missing_field",
            "detail": "Field 'to' is required",
        })
        return

    # Validate message_type
    if message_type not in ("text", "file"):
        await websocket.send_json({
            "type": "error",
            "code": "invalid_message_type",
            "detail": "Message type must be 'text' or 'file'",
        })
        return

    # Validate file_url if present
    if message_type == "file":
        if not file_url or not file_url.startswith("/uploads/"):
            await websocket.send_json({
                "type": "error",
                "code": "invalid_file_url",
                "detail": "Invalid file URL",
            })
            return

    if not content and not file_url:
        await websocket.send_json({
            "type": "error",
            "code": "empty_message",
            "detail": "Message content or file is required",
        })
        return

    if content and len(content) > settings.max_message_length:
        await websocket.send_json({
            "type": "error",
            "code": "message_too_long",
            "detail": f"Message exceeds {settings.max_message_length} characters",
        })
        return

    # --- Re-validate session (may have expired during connection) ---
    r = get_redis()
    if await r.get("lockdown:active") == "1":
        await websocket.send_json({
            "type": "error",
            "code": "lockdown",
            "detail": "Service is in lockdown mode",
        })
        return

    # --- Verify friendship (use a short-lived DB session) ---
    async with async_session() as db:
        friends = await are_friends(db, sender_id, receiver_id)
        if not friends:
            await websocket.send_json({
                "type": "error",
                "code": "not_friends",
                "detail": "You can only message accepted friends",
            })
            return

        # --- Store message ---
        delivered = manager.is_online(receiver_id)
        msg_data = await store_message(
            db,
            sender_id,
            receiver_id,
            content,
            message_type=message_type,
            file_url=file_url,
            is_delivered=delivered,
        )
        await db.commit()

    # --- Deliver to recipient if online ---
    if delivered:
        await manager.send_to_user(receiver_id, {
            "type": "new_message",
            "from": sender_id,
            "from_username": sender_username,
            "content": content,
            "message_type": message_type,
            "file_url": file_url,
            "message_id": msg_data["message_id"],
            "timestamp": msg_data["timestamp"],
        })

    # --- Confirm to sender ---
    await websocket.send_json({
        "type": "message_sent",
        "message_id": msg_data["message_id"],
        "timestamp": msg_data["timestamp"],
    })


async def deliver_offline_messages(user_id: str):
    """Send any undelivered messages to a user who just connected."""
    async with async_session() as db:
        pending = await get_undelivered_messages(db, user_id)
        if not pending:
            return

        delivered_ids = []
        for msg in pending:
            sent = await manager.send_to_user(user_id, {
                "type": "new_message",
                "from": msg["sender_id"],
                "from_username": "",  # Username not stored in messages; client resolves from friend list
                "content": msg["content"],
                "message_type": msg["message_type"],
                "file_url": msg["file_url"],
                "message_id": msg["message_id"],
                "timestamp": msg["timestamp"],
            })
            if sent:
                delivered_ids.append(msg["message_id"])

        if delivered_ids:
            await mark_messages_delivered(db, delivered_ids)
            await db.commit()
