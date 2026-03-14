"""Authentication API endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_team
from app.core.database import get_db
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    get_password_hash,
    verify_password,
)
from app.models.team import Team

router = APIRouter(prefix="/auth", tags=["auth"])


class TeamRegisterRequest(BaseModel):
    """Team registration request."""

    name: str
    email: EmailStr
    password: str


class TeamLoginRequest(BaseModel):
    """Team login request."""

    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    """Token response."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshRequest(BaseModel):
    """Token refresh request."""

    refresh_token: str


class TeamResponse(BaseModel):
    """Team response."""

    id: str
    name: str
    email: str
    harbor_project: str | None
    role: str
    is_banned: bool
    debug_enabled: bool
    api_token: str | None = None  # Only included when explicitly requested

    class Config:
        from_attributes = True


class ApiTokenResponse(BaseModel):
    """API token response for MCP authentication."""

    api_token: str
    message: str


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(
    request: TeamRegisterRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Register a new team."""
    # Check if team name already exists
    result = await db.execute(select(Team).where(Team.name == request.name))
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Team name already registered",
        )

    # Check if email already exists
    result = await db.execute(select(Team).where(Team.email == request.email))
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )

    # Create new team
    team = Team(
        name=request.name,
        email=request.email,
        password_hash=get_password_hash(request.password),
        harbor_project=request.name.lower().replace(" ", "-"),
    )
    db.add(team)
    await db.commit()
    await db.refresh(team)

    # Generate tokens
    access_token = create_access_token(data={"sub": str(team.id)})
    refresh_token = create_refresh_token(data={"sub": str(team.id)})

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
    )


@router.post("/login", response_model=TokenResponse)
async def login(
    request: TeamLoginRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Login with email and password."""
    # Find team by email
    result = await db.execute(select(Team).where(Team.email == request.email))
    team = result.scalar_one_or_none()

    if not team or not verify_password(request.password, team.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    # Generate tokens
    access_token = create_access_token(data={"sub": str(team.id)})
    refresh_token = create_refresh_token(data={"sub": str(team.id)})

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(
    request: RefreshRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Refresh access token."""
    payload = decode_token(request.refresh_token)

    if payload is None or payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )

    team_id = payload.get("sub")
    if not team_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )

    from uuid import UUID

    team = await db.get(Team, UUID(team_id))
    if not team:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Team not found",
        )

    # Generate new tokens
    access_token = create_access_token(data={"sub": str(team.id)})
    new_refresh_token = create_refresh_token(data={"sub": str(team.id)})

    return TokenResponse(
        access_token=access_token,
        refresh_token=new_refresh_token,
    )


@router.get("/me", response_model=TeamResponse)
async def get_me(
    current_team: Annotated[Team, Depends(get_current_team)],
):
    """Get current team information."""
    return TeamResponse(
        id=str(current_team.id),
        name=current_team.name,
        email=current_team.email,
        harbor_project=current_team.harbor_project,
        role=current_team.role,
        is_banned=current_team.is_banned,
        debug_enabled=current_team.debug_enabled,
    )


@router.get("/api-token", response_model=ApiTokenResponse)
async def get_api_token(
    current_team: Annotated[Team, Depends(get_current_team)],
):
    """Get the team's API token for MCP authentication.
    
    This token is used when calling Platform MCP tools.
    Each team has a unique, fixed token.
    """
    return ApiTokenResponse(
        api_token=current_team.api_token,
        message="Use this token in all MCP tool calls for authentication",
    )


@router.post("/api-token/reset", response_model=ApiTokenResponse)
async def reset_api_token(
    current_team: Annotated[Team, Depends(get_current_team)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Reset the team's API token.
    
    This will generate a new token and invalidate the old one.
    Use with caution - any agents using the old token will stop working.
    """
    from app.models.team import generate_api_token

    # Generate new token
    new_token = generate_api_token()
    current_team.api_token = new_token
    await db.commit()

    return ApiTokenResponse(
        api_token=new_token,
        message="API token has been reset. Update your agents with the new token.",
    )
