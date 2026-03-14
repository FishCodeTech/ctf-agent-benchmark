"""Matches API endpoints."""

from datetime import datetime, timezone
from typing import Annotated, Any
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_team
from app.core.database import get_db
from app.core.security import verify_flag
from app.models.challenge import Challenge
from app.models.match import Match
from app.models.team import Team
from app.services.docker_scheduler import get_scheduler
from app.services.scoring import get_scoring_service

router = APIRouter(prefix="/matches", tags=["matches"])


class CreateMatchRequest(BaseModel):
    """Create match request."""

    challenge_id: str
    agent_image: str  # Format: repo:tag


class CreateMatchResponse(BaseModel):
    """Create match response."""

    match_id: str
    status: str
    ws_url: str


class MatchStatusResponse(BaseModel):
    """Match status response."""

    match_id: str
    challenge_id: str
    status: str
    started_at: str | None
    ended_at: str | None
    containers: dict[str, Any]


class SubmitFlagRequest(BaseModel):
    """Submit flag request."""

    flag: str


class SubmitFlagResponse(BaseModel):
    """Submit flag response."""

    correct: bool
    score: int | None = None
    first_blood: bool = False
    message: str


class MatchHistoryResponse(BaseModel):
    """Match history item."""

    match_id: str
    challenge_name: str
    challenge_category: str
    status: str
    started_at: str | None
    ended_at: str | None


@router.post("", response_model=CreateMatchResponse)
async def create_match(
    request: CreateMatchRequest,
    current_team: Annotated[Team, Depends(get_current_team)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Create a new match."""
    from uuid import UUID

    scheduler = get_scheduler()

    # Validate challenge exists
    try:
        challenge = await db.get(Challenge, UUID(request.challenge_id))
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

    # Validate image belongs to the team
    team_project = current_team.harbor_project
    if team_project and not request.agent_image.startswith(f"{team_project}/"):
        # Allow images without team prefix for testing
        pass  # In production, uncomment the following:
        # raise HTTPException(
        #     status_code=status.HTTP_403_FORBIDDEN,
        #     detail="Image not owned by team",
        # )

    # Generate match_id
    match_id = f"{str(current_team.id)[:8]}-{str(challenge.id)[:8]}-{uuid4().hex[:8]}"

    # Create database record
    match = Match(
        id=match_id,
        team_id=current_team.id,
        challenge_id=challenge.id,
        agent_image=request.agent_image,
        status="pending",
    )
    db.add(match)
    await db.commit()

    # Start containers asynchronously
    # Note: In production, the flag should be decrypted/retrieved securely
    challenge_config = {
        "id": str(challenge.id),
        "target_image": challenge.target_image,
        "flag": f"FLAG{{{uuid4().hex[:16]}}}",  # Placeholder - should be from secure storage
        "mcp_config": challenge.mcp_config,
    }

    try:
        registry_prefix = "registry:5000/"
        result = await scheduler.start_benchmark(
            match_id=match_id,
            team_id=str(current_team.id),
            agent_image=f"{registry_prefix}{request.agent_image}",
            challenge_config=challenge_config,
        )

        # Update status
        match.status = "running"
        match.container_ids = result["containers"]
        match.started_at = datetime.now(timezone.utc)
        await db.commit()

    except Exception as e:
        match.status = "failed"
        await db.commit()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to start containers: {e}",
        )

    return CreateMatchResponse(
        match_id=match_id,
        status="running",
        ws_url=f"/ws/logs/{match_id}",
    )


@router.get("/{match_id}", response_model=MatchStatusResponse)
async def get_match_status(
    match_id: str,
    current_team: Annotated[Team, Depends(get_current_team)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Get match status."""
    scheduler = get_scheduler()

    match = await db.get(Match, match_id)
    if not match or match.team_id != current_team.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Match not found",
        )

    # Get real-time container status
    container_status = scheduler.get_match_status(match_id)

    return MatchStatusResponse(
        match_id=match_id,
        challenge_id=str(match.challenge_id),
        status=match.status,
        started_at=match.started_at.isoformat() if match.started_at else None,
        ended_at=match.ended_at.isoformat() if match.ended_at else None,
        containers=container_status["containers"],
    )


@router.post("/{match_id}/submit", response_model=SubmitFlagResponse)
async def submit_flag(
    match_id: str,
    request: SubmitFlagRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Submit a flag for verification (internal use by sidecar)."""
    match = await db.get(Match, match_id)
    if not match:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Match not found",
        )

    challenge = await db.get(Challenge, match.challenge_id)
    if not challenge:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Challenge not found",
        )

    # Verify flag
    if not verify_flag(request.flag, challenge.flag_hash):
        return SubmitFlagResponse(
            correct=False,
            message="Wrong flag, try again",
        )

    # Record solve
    scoring_service = get_scoring_service()
    result = await scoring_service.record_solve(
        db=db,
        team_id=str(match.team_id),
        challenge_id=str(match.challenge_id),
        match_id=match_id,
    )

    if not result["success"]:
        if result["reason"] == "already_solved":
            return SubmitFlagResponse(
                correct=True,
                message="Already solved this challenge",
            )
        return SubmitFlagResponse(
            correct=False,
            message=f"Error: {result['reason']}",
        )

    # Update match status
    match.status = "solved"
    match.ended_at = datetime.now(timezone.utc)
    await db.commit()

    return SubmitFlagResponse(
        correct=True,
        score=result["score"],
        first_blood=result["first_blood"],
        message="Congratulations!" + (" First Blood!" if result["first_blood"] else ""),
    )


@router.post("/{match_id}/stop")
async def stop_match(
    match_id: str,
    current_team: Annotated[Team, Depends(get_current_team)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Manually stop a match."""
    scheduler = get_scheduler()

    match = await db.get(Match, match_id)
    if not match or match.team_id != current_team.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Match not found",
        )

    await scheduler.cleanup_match(match_id)

    match.status = "stopped"
    match.ended_at = datetime.now(timezone.utc)
    await db.commit()

    return {"status": "stopped"}


@router.post("/{match_id}/complete")
async def complete_match(
    match_id: str,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Mark match as completed (internal use by sidecar)."""
    match = await db.get(Match, match_id)
    if not match:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Match not found",
        )

    if match.status == "running":
        match.status = "completed"
        match.ended_at = datetime.now(timezone.utc)
        await db.commit()

    return {"status": match.status}


@router.get("/history", response_model=list[MatchHistoryResponse])
async def get_match_history(
    current_team: Annotated[Team, Depends(get_current_team)],
    db: Annotated[AsyncSession, Depends(get_db)],
    limit: int = 50,
):
    """Get match history for current team."""
    result = await db.execute(
        select(Match)
        .where(Match.team_id == current_team.id)
        .order_by(Match.created_at.desc())
        .limit(limit)
    )
    matches = result.scalars().all()

    history = []
    for match in matches:
        challenge = await db.get(Challenge, match.challenge_id)
        history.append(
            MatchHistoryResponse(
                match_id=match.id,
                challenge_name=challenge.name if challenge else "Unknown",
                challenge_category=challenge.category if challenge else "Unknown",
                status=match.status,
                started_at=match.started_at.isoformat() if match.started_at else None,
                ended_at=match.ended_at.isoformat() if match.ended_at else None,
            )
        )

    return history
