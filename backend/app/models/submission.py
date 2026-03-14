"""Submission model for successful solves."""

import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, generate_uuid
from app.models.challenge import Challenge
from app.models.team import Team


class Submission(Base):
    """Submission model representing a successful solve."""

    __tablename__ = "submissions"
    __table_args__ = (
        UniqueConstraint("team_id", "challenge_id", name="uq_team_challenge"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=generate_uuid,
    )
    team_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("teams.id"),
        nullable=False,
        index=True,
    )
    challenge_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("challenges.id"),
        nullable=False,
        index=True,
    )
    match_id: Mapped[str | None] = mapped_column(
        String(100),
        ForeignKey("matches.id"),
        nullable=True,
    )
    status: Mapped[str] = mapped_column(String(20), default="solved", nullable=False)
    score: Mapped[int] = mapped_column(Integer, nullable=False)
    first_blood: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    submitted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    
    # Competition freeze tracking
    is_after_freeze: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)

    # Relationships
    team: Mapped["Team"] = relationship("Team", back_populates="submissions")
    challenge: Mapped["Challenge"] = relationship("Challenge", back_populates="submissions")

    def __repr__(self) -> str:
        return f"<Submission {self.team_id} -> {self.challenge_id} ({self.score}pts)>"
