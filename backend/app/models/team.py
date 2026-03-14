"""Team model for user/team authentication."""

import secrets
import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, generate_uuid

if TYPE_CHECKING:
    from app.models.match import Match
    from app.models.submission import Submission


class TeamRole:
    """Team role constants."""
    ADMIN = "admin"
    AUTHOR = "author"  # Can create/edit own challenges
    PLAYER = "player"  # Normal participant


def generate_api_token() -> str:
    """Generate a unique API token for MCP authentication."""
    return secrets.token_hex(32)


class Team(Base, TimestampMixin):
    """Team model representing a participating team."""

    __tablename__ = "teams"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=generate_uuid,
    )
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    harbor_project: Mapped[str | None] = mapped_column(String(100), unique=True, nullable=True)
    robot_token: Mapped[str | None] = mapped_column(Text, nullable=True)
    # API token for MCP authentication - unique per team, used for all MCP tool calls
    api_token: Mapped[str] = mapped_column(
        String(64), unique=True, nullable=False, index=True, default=generate_api_token
    )
    
    # Role and permissions
    role: Mapped[str] = mapped_column(
        String(20), default=TeamRole.PLAYER, nullable=False, index=True
    )
    
    # Ban status
    is_banned: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    banned_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    banned_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    
    # Debug mode permission
    debug_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # Relationships
    matches: Mapped[list["Match"]] = relationship("Match", back_populates="team")
    submissions: Mapped[list["Submission"]] = relationship("Submission", back_populates="team")

    @property
    def is_admin(self) -> bool:
        """Check if team has admin role."""
        return self.role == TeamRole.ADMIN

    @property
    def is_author(self) -> bool:
        """Check if team has author role."""
        return self.role in [TeamRole.ADMIN, TeamRole.AUTHOR]

    def __repr__(self) -> str:
        return f"<Team {self.name} [{self.role}]>"
