"""Competition model for managing CTF competitions."""

import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import Any

from sqlalchemy import Boolean, DateTime, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, generate_uuid


class CompetitionStatus(str, Enum):
    """Competition status enum."""
    DRAFT = "draft"           # Not visible to players
    UPCOMING = "upcoming"     # Visible but not started
    RUNNING = "running"       # Active, players can solve
    PAUSED = "paused"         # Temporarily paused
    ENDED = "ended"           # Ended, no more submissions
    ARCHIVED = "archived"     # Historical, read-only


class Competition(Base, TimestampMixin):
    """Competition model for managing timed CTF events."""

    __tablename__ = "competitions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=generate_uuid,
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    
    # Time settings
    start_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    freeze_time: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    
    # Status
    status: Mapped[str] = mapped_column(
        String(20),
        default=CompetitionStatus.DRAFT.value,
        nullable=False,
        index=True,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    
    # Rules
    allow_registration: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    max_team_size: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    flag_format: Mapped[str | None] = mapped_column(String(200), nullable=True)
    
    # Settings
    settings: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)

    @property
    def computed_status(self) -> CompetitionStatus:
        """Compute the actual status based on current time."""
        if self.status in [CompetitionStatus.DRAFT.value, CompetitionStatus.ARCHIVED.value, CompetitionStatus.PAUSED.value]:
            return CompetitionStatus(self.status)
        
        now = datetime.now(timezone.utc)
        
        if now < self.start_time:
            return CompetitionStatus.UPCOMING
        elif now > self.end_time:
            return CompetitionStatus.ENDED
        else:
            return CompetitionStatus.RUNNING

    @property
    def is_frozen(self) -> bool:
        """Check if leaderboard is frozen."""
        if not self.freeze_time:
            return False
        now = datetime.now(timezone.utc)
        return now >= self.freeze_time and now <= self.end_time

    @property
    def time_remaining(self) -> int | None:
        """Get remaining time in seconds, None if not running."""
        if self.computed_status != CompetitionStatus.RUNNING:
            return None
        now = datetime.now(timezone.utc)
        return int((self.end_time - now).total_seconds())

    @property
    def time_until_start(self) -> int | None:
        """Get time until start in seconds, None if already started."""
        if self.computed_status != CompetitionStatus.UPCOMING:
            return None
        now = datetime.now(timezone.utc)
        return int((self.start_time - now).total_seconds())

    def can_solve(self) -> tuple[bool, str]:
        """Check if solving is allowed.
        
        Returns:
            Tuple of (allowed, error_message)
        """
        status = self.computed_status
        
        if status == CompetitionStatus.DRAFT:
            return False, "Competition is not published"
        elif status == CompetitionStatus.UPCOMING:
            remaining = self.time_until_start
            if remaining:
                hours, remainder = divmod(remaining, 3600)
                minutes, seconds = divmod(remainder, 60)
                return False, f"Competition starts in {hours}h {minutes}m {seconds}s"
            return False, "Competition has not started"
        elif status == CompetitionStatus.PAUSED:
            return False, "Competition is paused"
        elif status == CompetitionStatus.ENDED:
            return False, "Competition has ended"
        elif status == CompetitionStatus.ARCHIVED:
            return False, "Competition is archived"
        elif status == CompetitionStatus.RUNNING:
            return True, ""
        
        return False, "Unknown competition status"

    def __repr__(self) -> str:
        return f"<Competition {self.name} [{self.status}]>"
