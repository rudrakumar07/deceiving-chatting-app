"""
Message service: storage, retrieval, and delivery tracking.
"""

import uuid as uuid_mod
from datetime import datetime, timezone

from sqlalchemy import and_, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from config.settings import settings
from models.message import Message


async def store_message(
    db: AsyncSession,
    sender_id: str,
    receiver_id: str,
    content: str,
    message_type: str = "text",
    file_url: str | None = None,
    is_delivered: bool = False,
) -> dict:
    """Save a message to the database."""
    msg = Message(
        sender_id=uuid_mod.UUID(sender_id),
        receiver_id=uuid_mod.UUID(receiver_id),
        content=content,
        message_type=message_type,
        file_url=file_url,
        is_delivered=is_delivered,
    )
    db.add(msg)
    await db.flush()

    return {
        "message_id": str(msg.id),
        "sender_id": sender_id,
        "receiver_id": receiver_id,
        "content": content,
        "message_type": message_type,
        "file_url": file_url,
        "is_delivered": is_delivered,
        "timestamp": msg.created_at.isoformat(),
    }


async def get_message_history(
    db: AsyncSession,
    user_id: str,
    friend_id: str,
    before: datetime | None = None,
    limit: int | None = None,
) -> list[dict]:
    """
    Get message history between two users, ordered newest first.
    Uses cursor-based pagination via the 'before' timestamp.
    """
    if limit is None:
        limit = settings.message_history_page_size

    query = (
        select(Message)
        .where(
            or_(
                and_(
                    Message.sender_id == user_id,
                    Message.receiver_id == friend_id,
                ),
                and_(
                    Message.sender_id == friend_id,
                    Message.receiver_id == user_id,
                ),
            )
        )
        .order_by(Message.created_at.desc())
        .limit(limit)
    )

    if before:
        query = query.where(Message.created_at < before)

    result = await db.execute(query)
    messages = result.scalars().all()

    return [
        {
            "message_id": str(m.id),
            "sender_id": str(m.sender_id),
            "receiver_id": str(m.receiver_id),
            "content": m.content,
            "message_type": m.message_type,
            "file_url": m.file_url,
            "timestamp": m.created_at.isoformat(),
        }
        for m in messages
    ]


async def get_undelivered_messages(
    db: AsyncSession, user_id: str
) -> list[dict]:
    """Get all undelivered messages for a user (for offline delivery on reconnect)."""
    result = await db.execute(
        select(Message)
        .where(
            Message.receiver_id == user_id,
            Message.is_delivered == False,
        )
        .order_by(Message.created_at.asc())
    )
    messages = result.scalars().all()

    return [
        {
            "message_id": str(m.id),
            "sender_id": str(m.sender_id),
            "content": m.content,
            "message_type": m.message_type,
            "file_url": m.file_url,
            "timestamp": m.created_at.isoformat(),
        }
        for m in messages
    ]


async def mark_messages_delivered(db: AsyncSession, message_ids: list[str]):
    """Mark a batch of messages as delivered."""
    if not message_ids:
        return
    uuids = [uuid_mod.UUID(mid) for mid in message_ids]
    await db.execute(
        update(Message)
        .where(Message.id.in_(uuids))
        .values(is_delivered=True)
    )
