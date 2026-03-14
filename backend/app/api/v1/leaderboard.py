"""Leaderboard API endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_team
from app.core.database import get_db
from app.models.team import Team
from app.services.scoring import get_scoring_service

router = APIRouter(prefix="/leaderboard", tags=["leaderboard"])


class LeaderboardEntry(BaseModel):
    """Leaderboard entry."""

    rank: int
    team_id: str
    team_name: str
    solve_count: int
    total_score: int
    last_submission: str | None


class LeaderboardResponse(BaseModel):
    """Leaderboard response."""

    entries: list[LeaderboardEntry]
    my_rank: int | None = None
    my_score: int | None = None


class FirstBloodEntry(BaseModel):
    """First blood entry."""

    id: str
    team_name: str
    challenge_name: str
    category: str
    score: int
    submitted_at: str


@router.get("", response_model=LeaderboardResponse)
async def get_leaderboard(
    current_team: Annotated[Team, Depends(get_current_team)],
    db: Annotated[AsyncSession, Depends(get_db)],
    limit: int = 100,
):
    """Get the leaderboard."""
    scoring_service = get_scoring_service()
    entries = await scoring_service.get_leaderboard(db, limit=limit)

    # Find current team's rank
    my_rank = None
    my_score = None
    for entry in entries:
        if entry["team_id"] == str(current_team.id):
            my_rank = entry["rank"]
            my_score = entry["total_score"]
            break

    return LeaderboardResponse(
        entries=[LeaderboardEntry(**entry) for entry in entries],
        my_rank=my_rank,
        my_score=my_score,
    )


@router.get("/first-bloods", response_model=list[FirstBloodEntry])
async def get_first_bloods(
    current_team: Annotated[Team, Depends(get_current_team)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Get all first blood submissions."""
    scoring_service = get_scoring_service()
    first_bloods = await scoring_service.get_first_bloods(db)

    return [FirstBloodEntry(**fb) for fb in first_bloods]
