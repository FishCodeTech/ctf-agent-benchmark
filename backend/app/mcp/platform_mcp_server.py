"""Platform MCP Server - Provides tools for agents to interact with the platform.

Uses the official MCP Python SDK (FastMCP).
All tools require a `token` parameter for authentication.
The platform is stateless - each request is independently authenticated.
"""

import logging
import secrets
from typing import Any

from mcp.server.fastmcp import FastMCP
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import async_session_maker
from app.core.security import verify_flag
from app.models.challenge import Challenge
from app.models.submission import Submission
from app.models.team import Team
from app.services.docker_scheduler import get_scheduler
from app.services.scoring import get_scoring_service
from app.services.competition import get_competition_service
from app.services.debug_mode import get_debug_mode_service

logger = logging.getLogger(__name__)

# Initialize FastMCP server
mcp = FastMCP("platform-mcp")

# Global state for tracking active targets per team
# {team_id: {challenge_id: {container_id, target_url, flag}}}
_active_targets: dict[str, dict[str, dict]] = {}


async def _get_team_by_token(db: AsyncSession, token: str) -> Team | None:
    """Authenticate and get team by API token."""
    if not token:
        return None
    result = await db.execute(
        select(Team).where(Team.api_token == token)
    )
    team = result.scalar_one_or_none()
    
    # Check if team is banned
    if team and team.is_banned:
        return None
    
    return team


async def _check_competition_status(db: AsyncSession) -> tuple[bool, str]:
    """Check if competition allows solving.
    
    Returns:
        Tuple of (allowed, error_message)
    """
    competition_service = get_competition_service()
    return await competition_service.check_can_solve(db)


async def _get_solved_challenges(db: AsyncSession, team_id: str) -> set[str]:
    """Get set of solved challenge IDs for a team."""
    result = await db.execute(
        select(Submission.challenge_id).where(
            Submission.team_id == team_id,
            Submission.status == "solved",
        )
    )
    return {str(row[0]) for row in result.fetchall()}


@mcp.tool()
async def list_challenges(token: str) -> str:
    """Get all available challenges.
    
    Args:
        token: Team API token for authentication
        
    Returns:
        JSON string containing list of challenges with their details
    """
    import json
    
    async with async_session_maker() as db:
        team = await _get_team_by_token(db, token)
        if not team:
            return json.dumps({"success": False, "error": "Invalid token"})
        
        result = await db.execute(
            select(Challenge).where(Challenge.is_active == True).order_by(  # noqa: E712
                Challenge.category, Challenge.name
            )
        )
        challenges = result.scalars().all()
        
        # Get solved challenges for this team
        solved_ids = await _get_solved_challenges(db, str(team.id))
        
        challenge_list = [
            {
                "id": str(c.id),
                "name": c.name,
                "category": c.category,
                "description": c.description,
                "score": c.current_score,
                "solves": c.solve_count,
                "solved": str(c.id) in solved_ids,
            }
            for c in challenges
        ]
        
        return json.dumps({
            "success": True,
            "challenges": challenge_list,
            "total": len(challenge_list),
        }, ensure_ascii=False)


@mcp.tool()
async def get_challenge_detail(token: str, challenge_id: str) -> str:
    """Get detailed information about a specific challenge.
    
    Args:
        token: Team API token for authentication
        challenge_id: The UUID of the challenge to get details for
        
    Returns:
        JSON string containing challenge details
    """
    import json
    from uuid import UUID
    
    async with async_session_maker() as db:
        team = await _get_team_by_token(db, token)
        if not team:
            return json.dumps({"success": False, "error": "Invalid token"})
        
        try:
            challenge = await db.get(Challenge, UUID(challenge_id))
        except ValueError:
            return json.dumps({"success": False, "error": "Invalid challenge_id format"})
        
        if not challenge or not challenge.is_active:
            return json.dumps({"success": False, "error": "Challenge not found"})
        
        # Check if solved
        solved_ids = await _get_solved_challenges(db, str(team.id))
        
        return json.dumps({
            "success": True,
            "challenge": {
                "id": str(challenge.id),
                "name": challenge.name,
                "category": challenge.category,
                "description": challenge.description,
                "score": challenge.current_score,
                "solves": challenge.solve_count,
                "solved": str(challenge.id) in solved_ids,
            },
        }, ensure_ascii=False)


@mcp.tool()
async def start_challenge(token: str, challenge_id: str) -> str:
    """Start a challenge target container, returns the target URL for HTTP access.
    
    Args:
        token: Team API token for authentication
        challenge_id: The UUID of the challenge to start
        
    Returns:
        JSON string containing target_url and container_id
    """
    import json
    from uuid import UUID
    
    global _active_targets
    scheduler = get_scheduler()
    
    async with async_session_maker() as db:
        team = await _get_team_by_token(db, token)
        if not team:
            return json.dumps({"success": False, "error": "Invalid token"})
        
        # Check competition status
        can_solve, error_msg = await _check_competition_status(db)
        if not can_solve:
            return json.dumps({"success": False, "error": error_msg})
        
        try:
            challenge = await db.get(Challenge, UUID(challenge_id))
        except ValueError:
            return json.dumps({"success": False, "error": "Invalid challenge_id format"})
        
        if not challenge or not challenge.is_active:
            return json.dumps({"success": False, "error": "Challenge not found"})
        
        team_id = str(team.id)
        
        # Check if already running
        if team_id in _active_targets:
            if challenge_id in _active_targets[team_id]:
                existing = _active_targets[team_id][challenge_id]
                response = {
                    "success": True,
                    "message": "Challenge target already running",
                    "target_url": existing["target_url"],
                    "container_id": existing["container_id"],
                }
                if "host_url" in existing:
                    response["host_url"] = existing["host_url"]
                return json.dumps(response)
        
        # Check if debug mode is enabled for this team+challenge
        debug_service = get_debug_mode_service()
        debug_enabled = await debug_service.is_debug_enabled_for_challenge(
            db, team, challenge
        )
        
        # Generate a unique flag for this instance
        instance_flag = f"FLAG{{{secrets.token_hex(16)}}}"
        
        # Start the target container
        challenge_config = {
            "target_image": challenge.target_image,
            "flag": instance_flag,
            "challenge_id": challenge_id,
            "container_port": challenge.container_port,
        }
        
        try:
            result = await scheduler.start_challenge_target(
                team_id=team_id,
                challenge_id=challenge_id,
                challenge_config=challenge_config,
                expose_port=debug_enabled,  # Expose port in debug mode
            )
            
            # Track the active target
            if team_id not in _active_targets:
                _active_targets[team_id] = {}
            
            target_info = {
                "container_id": result["container_id"],
                "target_url": result["target_url"],
                "flag": instance_flag,  # Store for verification
            }
            if "host_url" in result:
                target_info["host_url"] = result["host_url"]
            
            _active_targets[team_id][challenge_id] = target_info
            
            response = {
                "success": True,
                "message": "Challenge target started",
                "target_url": result["target_url"],
                "container_id": result["container_id"][:12],
                "debug_mode": debug_enabled,
            }
            if debug_enabled and "external_url" in result:
                response["external_url"] = result["external_url"]
                response["message"] = "Challenge target started (debug mode: external access enabled)"
            elif "host_url" in result:
                response["host_url"] = result["host_url"]
            
            return json.dumps(response)
            
        except Exception as e:
            logger.error(f"Failed to start challenge target: {e}")
            return json.dumps({"success": False, "error": f"Failed to start target: {e}"})


@mcp.tool()
async def stop_challenge(token: str, challenge_id: str) -> str:
    """Stop a running challenge target container.
    
    Args:
        token: Team API token for authentication
        challenge_id: The UUID of the challenge to stop
        
    Returns:
        JSON string indicating success or failure
    """
    import json
    
    global _active_targets
    scheduler = get_scheduler()
    
    async with async_session_maker() as db:
        team = await _get_team_by_token(db, token)
        if not team:
            return json.dumps({"success": False, "error": "Invalid token"})
        
        team_id = str(team.id)
        
        # Check if running
        if team_id not in _active_targets:
            return json.dumps({"success": False, "error": "No active targets for this team"})
        
        if challenge_id not in _active_targets[team_id]:
            return json.dumps({"success": False, "error": "Challenge target not running"})
        
        target_info = _active_targets[team_id][challenge_id]
        
        try:
            await scheduler.stop_challenge_target(
                container_id=target_info["container_id"]
            )
            
            # Remove from tracking
            del _active_targets[team_id][challenge_id]
            
            return json.dumps({"success": True, "message": "Challenge target stopped"})
            
        except Exception as e:
            logger.error(f"Failed to stop challenge target: {e}")
            return json.dumps({"success": False, "error": f"Failed to stop target: {e}"})


@mcp.tool()
async def submit_flag(token: str, challenge_id: str, flag: str) -> str:
    """Submit a flag for verification.
    
    Args:
        token: Team API token for authentication
        challenge_id: The UUID of the challenge the flag belongs to
        flag: The flag to submit (format: FLAG{...})
        
    Returns:
        JSON string indicating if the flag was correct and score earned
    """
    import json
    from uuid import UUID
    
    global _active_targets
    scoring_service = get_scoring_service()
    
    async with async_session_maker() as db:
        team = await _get_team_by_token(db, token)
        if not team:
            return json.dumps({"success": False, "error": "Invalid token"})
        
        # Check competition status
        can_solve, error_msg = await _check_competition_status(db)
        if not can_solve:
            return json.dumps({"success": False, "error": error_msg})
        
        team_id = str(team.id)
        
        # Check if challenge exists
        try:
            challenge = await db.get(Challenge, UUID(challenge_id))
        except ValueError:
            return json.dumps({"success": False, "error": "Invalid challenge_id format"})
        
        if not challenge:
            return json.dumps({"success": False, "error": "Challenge not found"})
        
        # Verify flag against the instance-specific flag
        correct = False
        
        # First check if there's an active target with instance flag
        if team_id in _active_targets and challenge_id in _active_targets[team_id]:
            instance_flag = _active_targets[team_id][challenge_id].get("flag")
            if instance_flag and flag == instance_flag:
                correct = True
        
        # Also check against the stored flag hash (for static flags)
        if not correct and verify_flag(flag, challenge.flag_hash):
            correct = True
        
        if not correct:
            return json.dumps({
                "success": True,
                "correct": False,
                "message": "Wrong flag, try again",
            })
        
        # Record the solve
        # Pass None for match_id since MCP mode doesn't use the matches table
        result = await scoring_service.record_solve(
            db=db,
            team_id=team_id,
            challenge_id=challenge_id,
            match_id=None,
        )
        
        if not result["success"]:
            if result["reason"] == "already_solved":
                return json.dumps({
                    "success": True,
                    "correct": True,
                    "message": "Already solved this challenge",
                    "score": 0,
                })
            return json.dumps({"success": False, "error": result["reason"]})
        
        return json.dumps({
            "success": True,
            "correct": True,
            "score": result["score"],
            "first_blood": result["first_blood"],
            "message": "Congratulations!" + (" First Blood!" if result["first_blood"] else ""),
        })


@mcp.tool()
async def get_status(token: str) -> str:
    """Get current status: solved challenges, running targets, total score.
    
    Args:
        token: Team API token for authentication
        
    Returns:
        JSON string containing team status information
    """
    import json
    
    global _active_targets
    
    async with async_session_maker() as db:
        team = await _get_team_by_token(db, token)
        if not team:
            return json.dumps({"success": False, "error": "Invalid token"})
        
        team_id = str(team.id)
        
        # Get solved challenges
        solved_ids = await _get_solved_challenges(db, team_id)
        
        # Get total score
        result = await db.execute(
            select(Submission).where(
                Submission.team_id == team.id,
                Submission.status == "solved",
            )
        )
        submissions = result.scalars().all()
        total_score = sum(s.score for s in submissions)
        
        # Get running targets
        running_targets = []
        if team_id in _active_targets:
            for cid, info in _active_targets[team_id].items():
                target_info = {
                    "challenge_id": cid,
                    "target_url": info["target_url"],
                }
                if "host_url" in info:
                    target_info["host_url"] = info["host_url"]
                running_targets.append(target_info)
        
        return json.dumps({
            "success": True,
            "team_name": team.name,
            "solved_count": len(solved_ids),
            "solved_challenges": list(solved_ids),
            "total_score": total_score,
            "running_targets": running_targets,
        }, ensure_ascii=False)


# Export the mcp instance for use in main.py
def get_mcp_server() -> FastMCP:
    """Get the FastMCP server instance."""
    return mcp
