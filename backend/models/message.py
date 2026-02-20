"""
DB model for chat messages.
"""

import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Index, Text, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from config.database import Base


class Message(Base):
    __tablename__ = "messages"

    # Message ID
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    
    # Who sent it and who gets it
    sender_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    receiver_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    
    # The actual text or caption
    content: Mapped[str] = mapped_column(Text, nullable=False)
    
    # Is it just text or a file upload?
    message_type: Mapped[str] = mapped_column(Text, nullable=False, default="text")
    
    # Path to the file if it's not a text message
    file_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    
    # Tracks if the recipient has seen it (used for offline delivery)
    is_delivered: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    
    # When was it sent?
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    # We index these so scrolling through chat history stays fast
    __table_args__ = (
        Index("idx_messages_sender", "sender_id"),
        Index("idx_messages_receiver", "receiver_id"),
        Index("idx_messages_conversation", "sender_id", "receiver_id", "created_at"),
        # Speed up fetching messages for users who just came back online
        Index(
            "idx_messages_undelivered",
            "receiver_id",
            "is_delivered",
            postgresql_where=text("is_delivered = false"),
        ),
    )
