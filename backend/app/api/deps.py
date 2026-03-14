"""API dependencies for authentication and authorization."""

from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import decode_token
from app.models.team import Team, TeamRole

security = HTTPBearer()


async def get_current_team(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(security)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Team:
    """Get the current authenticated team."""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    token = credentials.credentials
    payload = decode_token(token)

    if payload is None:
        raise credentials_exception

    if payload.get("type") != "access":
        raise credentials_exception

    team_id = payload.get("sub")
    if team_id is None:
        raise credentials_exception

    from uuid import UUID

    try:
        team = await db.get(Team, UUID(team_id))
    except ValueError:
        raise credentials_exception

    if team is None:
        raise credentials_exception

    # Check if team is banned
    if team.is_banned:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Account is banned: {team.banned_reason or 'No reason provided'}",
        )

    return team


async def get_current_active_team(
    current_team: Annotated[Team, Depends(get_current_team)],
) -> Team:
    """Get the current active (non-banned) team."""
    return current_team


async def get_admin_team(
    current_team: Annotated[Team, Depends(get_current_team)],
) -> Team:
    """Get the current team and verify admin role."""
    if not current_team.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required",
        )
    return current_team


async def get_author_team(
    current_team: Annotated[Team, Depends(get_current_team)],
) -> Team:
    """Get the current team and verify author or admin role."""
    if not current_team.is_author:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Author privileges required",
        )
    return current_team


def require_role(*roles: str):
    """Factory function to create role-checking dependencies.
    
    Usage:
        @router.get("/admin-only")
        async def admin_endpoint(
            team: Annotated[Team, Depends(require_role(TeamRole.ADMIN))]
        ):
            ...
    """
    async def role_checker(
        current_team: Annotated[Team, Depends(get_current_team)],
    ) -> Team:
        if current_team.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Required role: {', '.join(roles)}",
            )
        return current_team
    
    return role_checker
