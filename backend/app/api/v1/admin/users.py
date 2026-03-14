"""User/Team management API for admins."""

import logging
from datetime import datetime, timezone
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_admin_team, get_db
from app.core.database import get_db
from app.models.team import Team, TeamRole

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/users", tags=["admin-users"])


class UserResponse(BaseModel):
    """User response model."""
    id: str
    name: str
    email: str
    role: str
    is_banned: bool
    banned_reason: str | None
    banned_at: str | None
    debug_enabled: bool
    created_at: str


class UserListResponse(BaseModel):
    """User list response."""
    users: list[UserResponse]
    total: int
    page: int
    page_size: int


class UserUpdateRequest(BaseModel):
    """User update request."""
    role: str | None = None
    debug_enabled: bool | None = None


class BanUserRequest(BaseModel):
    """Ban user request."""
    reason: str


@router.get("", response_model=UserListResponse)
async def list_users(
    admin: Annotated[Team, Depends(get_admin_team)],
    db: Annotated[AsyncSession, Depends(get_db)],
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: str | None = None,
    role: str | None = None,
    is_banned: bool | None = None,
):
    """List all users with pagination and filters."""
    query = select(Team)
    count_query = select(func.count(Team.id))
    
    # Apply filters
    if search:
        search_filter = or_(
            Team.name.ilike(f"%{search}%"),
            Team.email.ilike(f"%{search}%"),
        )
        query = query.where(search_filter)
        count_query = count_query.where(search_filter)
    
    if role:
        query = query.where(Team.role == role)
        count_query = count_query.where(Team.role == role)
    
    if is_banned is not None:
        query = query.where(Team.is_banned == is_banned)
        count_query = count_query.where(Team.is_banned == is_banned)
    
    # Get total count
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0
    
    # Apply pagination
    offset = (page - 1) * page_size
    query = query.order_by(Team.created_at.desc()).offset(offset).limit(page_size)
    
    result = await db.execute(query)
    users = result.scalars().all()
    
    return UserListResponse(
        users=[
            UserResponse(
                id=str(u.id),
                name=u.name,
                email=u.email,
                role=u.role,
                is_banned=u.is_banned,
                banned_reason=u.banned_reason,
                banned_at=u.banned_at.isoformat() if u.banned_at else None,
                debug_enabled=u.debug_enabled,
                created_at=u.created_at.isoformat(),
            )
            for u in users
        ],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{user_id}", response_model=UserResponse)
async def get_user(
    user_id: UUID,
    admin: Annotated[Team, Depends(get_admin_team)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Get a specific user by ID."""
    user = await db.get(Team, user_id)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    
    return UserResponse(
        id=str(user.id),
        name=user.name,
        email=user.email,
        role=user.role,
        is_banned=user.is_banned,
        banned_reason=user.banned_reason,
        banned_at=user.banned_at.isoformat() if user.banned_at else None,
        debug_enabled=user.debug_enabled,
        created_at=user.created_at.isoformat(),
    )


@router.put("/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: UUID,
    request: UserUpdateRequest,
    admin: Annotated[Team, Depends(get_admin_team)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Update user role or settings."""
    user = await db.get(Team, user_id)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    
    # Prevent self-demotion
    if user.id == admin.id and request.role and request.role != TeamRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot change your own admin role",
        )
    
    # Validate role
    if request.role:
        valid_roles = [TeamRole.ADMIN, TeamRole.AUTHOR, TeamRole.PLAYER]
        if request.role not in valid_roles:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid role. Must be one of: {', '.join(valid_roles)}",
            )
        user.role = request.role
    
    if request.debug_enabled is not None:
        user.debug_enabled = request.debug_enabled
    
    await db.commit()
    await db.refresh(user)
    
    logger.info(f"Admin {admin.name} updated user {user.name}")
    
    return UserResponse(
        id=str(user.id),
        name=user.name,
        email=user.email,
        role=user.role,
        is_banned=user.is_banned,
        banned_reason=user.banned_reason,
        banned_at=user.banned_at.isoformat() if user.banned_at else None,
        debug_enabled=user.debug_enabled,
        created_at=user.created_at.isoformat(),
    )


@router.post("/{user_id}/ban")
async def ban_user(
    user_id: UUID,
    request: BanUserRequest,
    admin: Annotated[Team, Depends(get_admin_team)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Ban a user."""
    user = await db.get(Team, user_id)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    
    # Prevent self-ban
    if user.id == admin.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot ban yourself",
        )
    
    # Prevent banning other admins
    if user.role == TeamRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot ban another admin",
        )
    
    user.is_banned = True
    user.banned_reason = request.reason
    user.banned_at = datetime.now(timezone.utc)
    
    await db.commit()
    
    logger.info(f"Admin {admin.name} banned user {user.name}: {request.reason}")
    
    return {"status": "success", "message": f"User {user.name} has been banned"}


@router.post("/{user_id}/unban")
async def unban_user(
    user_id: UUID,
    admin: Annotated[Team, Depends(get_admin_team)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Unban a user."""
    user = await db.get(Team, user_id)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    
    if not user.is_banned:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User is not banned",
        )
    
    user.is_banned = False
    user.banned_reason = None
    user.banned_at = None
    
    await db.commit()
    
    logger.info(f"Admin {admin.name} unbanned user {user.name}")
    
    return {"status": "success", "message": f"User {user.name} has been unbanned"}
