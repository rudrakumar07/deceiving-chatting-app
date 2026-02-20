"""
Standard User model for the DB. 
"""

import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Index, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from config.database import Base


class User(Base):
    __tablename__ = "users"

    # User ID - we use UUIDs to make it harder to guess user count
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    
    # Needs to be unique so people can't steal usernames
    username: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    
    # What others see in chat
    display_name: Mapped[str] = mapped_column(String(64), nullable=False)
    
    # Hashed password. Never store plain text!
    password_hash: Mapped[str] = mapped_column(String(128), nullable=False)
    
    # 'user' or 'admin'
    role: Mapped[str] = mapped_column(String(8), nullable=False, default="user")
    
    # Set this to False to ban someone or soft-delete
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    
    # Record keeping
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    # Adding indexes so lookups are fast when the DB grows
    __table_args__ = (
        Index("idx_users_username", "username"),
        Index("idx_users_role", "role"),
    )
