"""Challenge management API for admins."""

import hashlib
import logging
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_admin_team, get_author_team, get_db
from app.core.database import get_db
from app.models.challenge import Challenge, ChallengeDifficulty, ChallengeStatus
from app.models.team import Team

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/challenges", tags=["admin-challenges"])


class HintModel(BaseModel):
    """Hint model."""
    content: str
    cost: int = 0
    unlocked_after_minutes: int = 0


class AttachmentModel(BaseModel):
    """Attachment model."""
    name: str
    url: str


class ChallengeCreateRequest(BaseModel):
    """Challenge creation request."""
    name: str
    category: str
    description: str | None = None
    base_score: int = 100
    bonus_score: int = 400
    decay_factor: float = 0.1
    target_image: str
    container_port: int = 8080
    container_env: dict[str, Any] = {}
    flag: str  # Plain text flag, will be hashed
    flag_type: str = "static"
    difficulty: str = ChallengeDifficulty.MEDIUM
    hints: list[HintModel] = []
    attachments: list[AttachmentModel] = []
    status: str = ChallengeStatus.DRAFT
    allow_debug: bool = True
    sort_order: int = 0


class ChallengeUpdateRequest(BaseModel):
    """Challenge update request."""
    name: str | None = None
    category: str | None = None
    description: str | None = None
    base_score: int | None = None
    bonus_score: int | None = None
    decay_factor: float | None = None
    target_image: str | None = None
    container_port: int | None = None
    container_env: dict[str, Any] | None = None
    flag: str | None = None  # If provided, will update flag hash
    flag_type: str | None = None
    difficulty: str | None = None
    hints: list[HintModel] | None = None
    attachments: list[AttachmentModel] | None = None
    status: str | None = None
    is_active: bool | None = None
    allow_debug: bool | None = None
    sort_order: int | None = None


class ChallengeResponse(BaseModel):
    """Challenge response model."""
    id: str
    name: str
    category: str
    description: str | None
    base_score: int
    bonus_score: int
    decay_factor: float
    current_score: int
    target_image: str
    container_port: int
    container_env: dict[str, Any]
    flag_type: str
    difficulty: str
    hints: list[dict[str, Any]]
    attachments: list[dict[str, Any]]
    status: str
    is_active: bool
    allow_debug: bool
    sort_order: int
    solve_count: int
    author_id: str | None
    created_at: str
    updated_at: str


class ChallengeListResponse(BaseModel):
    """Challenge list response."""
    challenges: list[ChallengeResponse]
    total: int


def hash_flag(flag: str) -> str:
    """Hash a flag for storage."""
    return hashlib.sha256(flag.encode()).hexdigest()


@router.get("", response_model=ChallengeListResponse)
async def list_challenges(
    author: Annotated[Team, Depends(get_author_team)],
    db: Annotated[AsyncSession, Depends(get_db)],
    category: str | None = None,
    status_filter: str | None = Query(None, alias="status"),
    include_inactive: bool = False,
):
    """List all challenges (admin/author view with all details)."""
    query = select(Challenge)
    
    # Non-admins can only see their own challenges
    if not author.is_admin:
        query = query.where(Challenge.author_id == author.id)
    
    if category:
        query = query.where(Challenge.category == category)
    
    if status_filter:
        query = query.where(Challenge.status == status_filter)
    
    if not include_inactive:
        query = query.where(Challenge.is_active == True)  # noqa: E712
    
    query = query.order_by(Challenge.sort_order, Challenge.category, Challenge.name)
    
    result = await db.execute(query)
    challenges = result.scalars().all()
    
    return ChallengeListResponse(
        challenges=[
            ChallengeResponse(
                id=str(c.id),
                name=c.name,
                category=c.category,
                description=c.description,
                base_score=c.base_score,
                bonus_score=c.bonus_score,
                decay_factor=c.decay_factor,
                current_score=c.current_score,
                target_image=c.target_image,
                container_port=c.container_port,
                container_env=c.container_env,
                flag_type=c.flag_type,
                difficulty=c.difficulty,
                hints=c.hints,
                attachments=c.attachments,
                status=c.status,
                is_active=c.is_active,
                allow_debug=c.allow_debug,
                sort_order=c.sort_order,
                solve_count=c.solve_count,
                author_id=str(c.author_id) if c.author_id else None,
                created_at=c.created_at.isoformat(),
                updated_at=c.updated_at.isoformat(),
            )
            for c in challenges
        ],
        total=len(challenges),
    )


@router.post("", response_model=ChallengeResponse, status_code=status.HTTP_201_CREATED)
async def create_challenge(
    request: ChallengeCreateRequest,
    author: Annotated[Team, Depends(get_author_team)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Create a new challenge."""
    # Validate difficulty
    valid_difficulties = [
        ChallengeDifficulty.EASY,
        ChallengeDifficulty.MEDIUM,
        ChallengeDifficulty.HARD,
        ChallengeDifficulty.INSANE,
    ]
    if request.difficulty not in valid_difficulties:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid difficulty. Must be one of: {', '.join(valid_difficulties)}",
        )
    
    # Validate status
    valid_statuses = [
        ChallengeStatus.DRAFT,
        ChallengeStatus.PUBLISHED,
        ChallengeStatus.HIDDEN,
    ]
    if request.status not in valid_statuses:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid status. Must be one of: {', '.join(valid_statuses)}",
        )
    
    challenge = Challenge(
        name=request.name,
        category=request.category,
        description=request.description,
        base_score=request.base_score,
        bonus_score=request.bonus_score,
        decay_factor=request.decay_factor,
        target_image=request.target_image,
        container_port=request.container_port,
        container_env=request.container_env,
        flag_hash=hash_flag(request.flag),
        flag_type=request.flag_type,
        difficulty=request.difficulty,
        hints=[h.model_dump() for h in request.hints],
        attachments=[a.model_dump() for a in request.attachments],
        status=request.status,
        is_active=request.status == ChallengeStatus.PUBLISHED,
        allow_debug=request.allow_debug,
        sort_order=request.sort_order,
        author_id=author.id,
    )
    
    db.add(challenge)
    await db.commit()
    await db.refresh(challenge)
    
    logger.info(f"Author {author.name} created challenge '{challenge.name}'")
    
    return ChallengeResponse(
        id=str(challenge.id),
        name=challenge.name,
        category=challenge.category,
        description=challenge.description,
        base_score=challenge.base_score,
        bonus_score=challenge.bonus_score,
        decay_factor=challenge.decay_factor,
        current_score=challenge.current_score,
        target_image=challenge.target_image,
        container_port=challenge.container_port,
        container_env=challenge.container_env,
        flag_type=challenge.flag_type,
        difficulty=challenge.difficulty,
        hints=challenge.hints,
        attachments=challenge.attachments,
        status=challenge.status,
        is_active=challenge.is_active,
        allow_debug=challenge.allow_debug,
        sort_order=challenge.sort_order,
        solve_count=challenge.solve_count,
        author_id=str(challenge.author_id) if challenge.author_id else None,
        created_at=challenge.created_at.isoformat(),
        updated_at=challenge.updated_at.isoformat(),
    )


@router.get("/{challenge_id}", response_model=ChallengeResponse)
async def get_challenge(
    challenge_id: UUID,
    author: Annotated[Team, Depends(get_author_team)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Get a specific challenge by ID."""
    challenge = await db.get(Challenge, challenge_id)
    
    if not challenge:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Challenge not found",
        )
    
    # Non-admins can only see their own challenges
    if not author.is_admin and challenge.author_id != author.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to view this challenge",
        )
    
    return ChallengeResponse(
        id=str(challenge.id),
        name=challenge.name,
        category=challenge.category,
        description=challenge.description,
        base_score=challenge.base_score,
        bonus_score=challenge.bonus_score,
        decay_factor=challenge.decay_factor,
        current_score=challenge.current_score,
        target_image=challenge.target_image,
        container_port=challenge.container_port,
        container_env=challenge.container_env,
        flag_type=challenge.flag_type,
        difficulty=challenge.difficulty,
        hints=challenge.hints,
        attachments=challenge.attachments,
        status=challenge.status,
        is_active=challenge.is_active,
        allow_debug=challenge.allow_debug,
        sort_order=challenge.sort_order,
        solve_count=challenge.solve_count,
        author_id=str(challenge.author_id) if challenge.author_id else None,
        created_at=challenge.created_at.isoformat(),
        updated_at=challenge.updated_at.isoformat(),
    )


@router.put("/{challenge_id}", response_model=ChallengeResponse)
async def update_challenge(
    challenge_id: UUID,
    request: ChallengeUpdateRequest,
    author: Annotated[Team, Depends(get_author_team)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Update a challenge."""
    challenge = await db.get(Challenge, challenge_id)
    
    if not challenge:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Challenge not found",
        )
    
    # Non-admins can only edit their own challenges
    if not author.is_admin and challenge.author_id != author.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to edit this challenge",
        )
    
    # Update fields
    if request.name is not None:
        challenge.name = request.name
    if request.category is not None:
        challenge.category = request.category
    if request.description is not None:
        challenge.description = request.description
    if request.base_score is not None:
        challenge.base_score = request.base_score
    if request.bonus_score is not None:
        challenge.bonus_score = request.bonus_score
    if request.decay_factor is not None:
        challenge.decay_factor = request.decay_factor
    if request.target_image is not None:
        challenge.target_image = request.target_image
    if request.container_port is not None:
        challenge.container_port = request.container_port
    if request.container_env is not None:
        challenge.container_env = request.container_env
    if request.flag is not None:
        challenge.flag_hash = hash_flag(request.flag)
    if request.flag_type is not None:
        challenge.flag_type = request.flag_type
    if request.difficulty is not None:
        challenge.difficulty = request.difficulty
    if request.hints is not None:
        challenge.hints = [h.model_dump() for h in request.hints]
    if request.attachments is not None:
        challenge.attachments = [a.model_dump() for a in request.attachments]
    if request.status is not None:
        challenge.status = request.status
        # Auto-update is_active based on status
        challenge.is_active = request.status == ChallengeStatus.PUBLISHED
    if request.is_active is not None:
        challenge.is_active = request.is_active
    if request.allow_debug is not None:
        challenge.allow_debug = request.allow_debug
    if request.sort_order is not None:
        challenge.sort_order = request.sort_order
    
    await db.commit()
    await db.refresh(challenge)
    
    logger.info(f"Author {author.name} updated challenge '{challenge.name}'")
    
    return ChallengeResponse(
        id=str(challenge.id),
        name=challenge.name,
        category=challenge.category,
        description=challenge.description,
        base_score=challenge.base_score,
        bonus_score=challenge.bonus_score,
        decay_factor=challenge.decay_factor,
        current_score=challenge.current_score,
        target_image=challenge.target_image,
        container_port=challenge.container_port,
        container_env=challenge.container_env,
        flag_type=challenge.flag_type,
        difficulty=challenge.difficulty,
        hints=challenge.hints,
        attachments=challenge.attachments,
        status=challenge.status,
        is_active=challenge.is_active,
        allow_debug=challenge.allow_debug,
        sort_order=challenge.sort_order,
        solve_count=challenge.solve_count,
        author_id=str(challenge.author_id) if challenge.author_id else None,
        created_at=challenge.created_at.isoformat(),
        updated_at=challenge.updated_at.isoformat(),
    )


@router.delete("/{challenge_id}")
async def delete_challenge(
    challenge_id: UUID,
    admin: Annotated[Team, Depends(get_admin_team)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Delete a challenge (admin only)."""
    challenge = await db.get(Challenge, challenge_id)
    
    if not challenge:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Challenge not found",
        )
    
    # Check if challenge has submissions
    if challenge.solve_count > 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete a challenge that has been solved. Set it to hidden instead.",
        )
    
    await db.delete(challenge)
    await db.commit()
    
    logger.info(f"Admin {admin.name} deleted challenge '{challenge.name}'")
    
    return {"status": "success", "message": f"Challenge '{challenge.name}' has been deleted"}
