"""Admin statistics and dashboard API."""

import logging
from typing import Annotated, Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_admin_team, get_db
from app.core.database import get_db
from app.models.challenge import Challenge
from app.models.competition import Competition
from app.models.submission import Submission
from app.models.team import Team

import docker
from docker.errors import DockerException

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/stats", tags=["admin-stats"])


class PlatformStats(BaseModel):
    """Platform statistics."""
    total_teams: int
    total_challenges: int
    total_submissions: int
    total_solves: int
    active_competition: str | None
    competition_status: str | None


class DockerStats(BaseModel):
    """Docker container statistics."""
    running_containers: int
    agent_containers: int
    target_containers: int
    error: str | None = None


class DashboardResponse(BaseModel):
    """Dashboard response."""
    platform: PlatformStats
    docker: DockerStats


@router.get("/dashboard", response_model=DashboardResponse)
async def get_dashboard_stats(
    admin: Annotated[Team, Depends(get_admin_team)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Get dashboard statistics for admins."""
    
    # Platform stats
    total_teams_result = await db.execute(select(func.count(Team.id)))
    total_teams = total_teams_result.scalar() or 0
    
    total_challenges_result = await db.execute(select(func.count(Challenge.id)))
    total_challenges = total_challenges_result.scalar() or 0
    
    total_submissions_result = await db.execute(select(func.count(Submission.id)))
    total_submissions = total_submissions_result.scalar() or 0
    
    total_solves_result = await db.execute(
        select(func.count(Submission.id)).where(Submission.status == "solved")
    )
    total_solves = total_solves_result.scalar() or 0
    
    # Active competition
    active_comp_result = await db.execute(
        select(Competition).where(Competition.is_active == True)  # noqa: E712
    )
    active_competition = active_comp_result.scalar_one_or_none()
    
    platform_stats = PlatformStats(
        total_teams=total_teams,
        total_challenges=total_challenges,
        total_submissions=total_submissions,
        total_solves=total_solves,
        active_competition=active_competition.name if active_competition else None,
        competition_status=active_competition.computed_status.value if active_competition else None,
    )
    
    # Docker stats
    docker_stats = DockerStats(
        running_containers=0,
        agent_containers=0,
        target_containers=0,
    )
    
    try:
        client = docker.DockerClient(base_url="unix:///var/run/docker.sock")
        containers = client.containers.list()
        
        docker_stats.running_containers = len(containers)
        
        for container in containers:
            labels = container.labels
            if labels.get("created_by") == "benchmark-platform":
                role = labels.get("role")
                if role == "agent":
                    docker_stats.agent_containers += 1
                elif role == "target":
                    docker_stats.target_containers += 1
    except DockerException as e:
        docker_stats.error = str(e)
        logger.warning(f"Failed to get Docker stats: {e}")
    
    return DashboardResponse(
        platform=platform_stats,
        docker=docker_stats,
    )


@router.get("/challenges/stats")
async def get_challenge_stats(
    admin: Annotated[Team, Depends(get_admin_team)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Get challenge solve statistics."""
    result = await db.execute(
        select(
            Challenge.id,
            Challenge.name,
            Challenge.category,
            Challenge.difficulty,
            Challenge.solve_count,
            Challenge.current_score,
        )
        .where(Challenge.is_active == True)  # noqa: E712
        .order_by(Challenge.solve_count.desc())
    )
    
    challenges = result.fetchall()
    
    return {
        "challenges": [
            {
                "id": str(c.id),
                "name": c.name,
                "category": c.category,
                "difficulty": c.difficulty,
                "solve_count": c.solve_count,
                "current_score": c.current_score,
            }
            for c in challenges
        ]
    }


@router.get("/submissions/recent")
async def get_recent_submissions(
    admin: Annotated[Team, Depends(get_admin_team)],
    db: Annotated[AsyncSession, Depends(get_db)],
    limit: int = 20,
):
    """Get recent submissions."""
    result = await db.execute(
        select(Submission, Team.name.label("team_name"), Challenge.name.label("challenge_name"))
        .join(Team, Submission.team_id == Team.id)
        .join(Challenge, Submission.challenge_id == Challenge.id)
        .order_by(Submission.submitted_at.desc())
        .limit(limit)
    )
    
    submissions = result.fetchall()
    
    return {
        "submissions": [
            {
                "id": str(s.Submission.id),
                "team_name": s.team_name,
                "challenge_name": s.challenge_name,
                "score": s.Submission.score,
                "first_blood": s.Submission.first_blood,
                "submitted_at": s.Submission.submitted_at.isoformat(),
            }
            for s in submissions
        ]
    }
