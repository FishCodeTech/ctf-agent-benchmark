"""Challenge model for CTF challenges."""

import uuid
from typing import TYPE_CHECKING, Any

from sqlalchemy import Boolean, Float, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSON, JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, generate_uuid

if TYPE_CHECKING:
    from app.models.match import Match
    from app.models.submission import Submission


class ChallengeDifficulty:
    """Challenge difficulty constants."""
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"
    INSANE = "insane"


class ChallengeStatus:
    """Challenge status constants."""
    DRAFT = "draft"         # Not visible to players
    PUBLISHED = "published" # Visible and solvable
    HIDDEN = "hidden"       # Temporarily hidden


class Challenge(Base, TimestampMixin):
    """Challenge model representing a CTF challenge."""

    __tablename__ = "challenges"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=generate_uuid,
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    category: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    
    # Scoring
    base_score: Mapped[int] = mapped_column(Integer, default=100, nullable=False)
    bonus_score: Mapped[int] = mapped_column(Integer, default=400, nullable=False)
    decay_factor: Mapped[float] = mapped_column(Float, default=0.1, nullable=False)
    
    # Docker configuration
    target_image: Mapped[str] = mapped_column(String(300), nullable=False)
    mcp_config: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    
    # Container settings
    container_port: Mapped[int] = mapped_column(Integer, default=8080, nullable=False)
    container_env: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    
    # Flag
    flag_hash: Mapped[str] = mapped_column(String(128), nullable=False)
    flag_type: Mapped[str] = mapped_column(String(20), default="static", nullable=False)  # static, dynamic
    
    # Stats
    solve_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    
    # Status and visibility
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    status: Mapped[str] = mapped_column(
        String(20), default=ChallengeStatus.DRAFT, nullable=False, index=True
    )
    
    # Difficulty
    difficulty: Mapped[str] = mapped_column(
        String(20), default=ChallengeDifficulty.MEDIUM, nullable=False, index=True
    )
    
    # Hints (JSON array of {content, cost, unlocked_after_minutes})
    hints: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, default=list, nullable=False)
    
    # Attachments (JSON array of {name, url})
    attachments: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, default=list, nullable=False)
    
    # Author
    author_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True, index=True)
    
    # Debug mode
    allow_debug: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    
    # Display order
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Relationships
    matches: Mapped[list["Match"]] = relationship("Match", back_populates="challenge")
    submissions: Mapped[list["Submission"]] = relationship("Submission", back_populates="challenge")

    @property
    def current_score(self) -> int:
        """Calculate current dynamic score based on solve count."""
        score = self.base_score + self.bonus_score / (self.decay_factor * self.solve_count + 1)
        return int(round(score))

    @property
    def is_published(self) -> bool:
        """Check if challenge is published and active."""
        return self.is_active and self.status == ChallengeStatus.PUBLISHED

    def __repr__(self) -> str:
        return f"<Challenge {self.name} [{self.category}] ({self.difficulty})>"
