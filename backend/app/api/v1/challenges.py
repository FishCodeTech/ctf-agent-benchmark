"""Challenges API endpoints."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_team
from app.core.database import get_db
from app.models.challenge import Challenge
from app.models.match import Match
from app.models.submission import Submission
from app.models.team import Team

router = APIRouter(prefix="/challenges", tags=["challenges"])


class ChallengeResponse(BaseModel):
    """Challenge response."""

    id: str
    name: str
    category: str
    description: str | None
    score: int
    solves: int
    solved: bool = False

    class Config:
        from_attributes = True


class ChallengeListResponse(BaseModel):
    """Challenge list response."""

    challenges: list[ChallengeResponse]
    total: int


class ChallengeDetailResponse(ChallengeResponse):
    """Challenge detail response."""

    mcp_config: dict[str, Any]


class MatchAttemptResponse(BaseModel):
    """Single match attempt for a challenge."""

    match_id: str
    agent_image: str
    status: str
    started_at: str | None
    ended_at: str | None
    duration_seconds: int | None


class ChallengeAttemptsResponse(BaseModel):
    """Response for challenge attempts by the current team."""

    challenge_id: str
    challenge_name: str
    total_attempts: int
    solved: bool
    solved_at: str | None
    score: int | None
    first_blood: bool
    attempts: list[MatchAttemptResponse]


@router.get("", response_model=ChallengeListResponse)
async def list_challenges(
    current_team: Annotated[Team, Depends(get_current_team)],
    db: Annotated[AsyncSession, Depends(get_db)],
    category: str | None = None,
):
    """List all active challenges."""
    # Get all active challenges
    query = select(Challenge).where(Challenge.is_active == True)  # noqa: E712
    if category:
        query = query.where(Challenge.category == category)

    result = await db.execute(query.order_by(Challenge.category, Challenge.name))
    challenges = result.scalars().all()

    # Get solved challenges for current team
    solved_result = await db.execute(
        select(Submission.challenge_id).where(
            Submission.team_id == current_team.id,
            Submission.status == "solved",
        )
    )
    solved_ids = {str(row[0]) for row in solved_result.fetchall()}

    challenge_responses = [
        ChallengeResponse(
            id=str(c.id),
            name=c.name,
            category=c.category,
            description=c.description,
            score=c.current_score,
            solves=c.solve_count,
            solved=str(c.id) in solved_ids,
        )
        for c in challenges
    ]

    return ChallengeListResponse(
        challenges=challenge_responses,
        total=len(challenge_responses),
    )


@router.get("/{challenge_id}", response_model=ChallengeDetailResponse)
async def get_challenge(
    challenge_id: str,
    current_team: Annotated[Team, Depends(get_current_team)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Get challenge details."""
    from uuid import UUID

    try:
        challenge = await db.get(Challenge, UUID(challenge_id))
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Challenge not found",
        )

    if not challenge or not challenge.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Challenge not found",
        )

    # Check if solved
    solved_result = await db.execute(
        select(Submission).where(
            Submission.team_id == current_team.id,
            Submission.challenge_id == challenge.id,
            Submission.status == "solved",
        )
    )
    is_solved = solved_result.scalar_one_or_none() is not None

    return ChallengeDetailResponse(
        id=str(challenge.id),
        name=challenge.name,
        category=challenge.category,
        description=challenge.description,
        score=challenge.current_score,
        solves=challenge.solve_count,
        solved=is_solved,
        mcp_config=challenge.mcp_config,
    )


@router.get("/{challenge_id}/attempts", response_model=ChallengeAttemptsResponse)
async def get_challenge_attempts(
    challenge_id: str,
    current_team: Annotated[Team, Depends(get_current_team)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Get all attempts by the current team for a specific challenge."""
    from uuid import UUID

    try:
        challenge_uuid = UUID(challenge_id)
        challenge = await db.get(Challenge, challenge_uuid)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Challenge not found",
        )

    if not challenge or not challenge.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Challenge not found",
        )

    # Get all matches for this team and challenge
    matches_result = await db.execute(
        select(Match)
        .where(
            Match.team_id == current_team.id,
            Match.challenge_id == challenge_uuid,
        )
        .order_by(Match.created_at.desc())
    )
    matches = matches_result.scalars().all()

    # Get submission info if solved
    submission_result = await db.execute(
        select(Submission).where(
            Submission.team_id == current_team.id,
            Submission.challenge_id == challenge_uuid,
            Submission.status == "solved",
        )
    )
    submission = submission_result.scalar_one_or_none()

    # Build attempts list
    attempts = []
    for match in matches:
        duration = None
        if match.started_at and match.ended_at:
            duration = int((match.ended_at - match.started_at).total_seconds())

        attempts.append(
            MatchAttemptResponse(
                match_id=match.id,
                agent_image=match.agent_image,
                status=match.status,
                started_at=match.started_at.isoformat() if match.started_at else None,
                ended_at=match.ended_at.isoformat() if match.ended_at else None,
                duration_seconds=duration,
            )
        )

    return ChallengeAttemptsResponse(
        challenge_id=str(challenge.id),
        challenge_name=challenge.name,
        total_attempts=len(attempts),
        solved=submission is not None,
        solved_at=submission.submitted_at.isoformat() if submission else None,
        score=submission.score if submission else None,
        first_blood=submission.first_blood if submission else False,
        attempts=attempts,
    )
