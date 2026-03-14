"""Competition management API for admins."""

import logging
from datetime import datetime, timedelta, timezone
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_admin_team, get_db
from app.core.database import get_db
from app.models.competition import Competition, CompetitionStatus
from app.models.team import Team

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/competition", tags=["admin-competition"])


class CompetitionCreateRequest(BaseModel):
    """Competition creation request."""
    name: str
    description: str | None = None
    start_time: datetime
    end_time: datetime
    freeze_time: datetime | None = None
    allow_registration: bool = True
    max_team_size: int = 1
    flag_format: str | None = None
    settings: dict[str, Any] = {}


class CompetitionUpdateRequest(BaseModel):
    """Competition update request."""
    name: str | None = None
    description: str | None = None
    start_time: datetime | None = None
    end_time: datetime | None = None
    freeze_time: datetime | None = None
    status: str | None = None
    allow_registration: bool | None = None
    max_team_size: int | None = None
    flag_format: str | None = None
    settings: dict[str, Any] | None = None


class CompetitionResponse(BaseModel):
    """Competition response model."""
    id: str
    name: str
    description: str | None
    start_time: str
    end_time: str
    freeze_time: str | None
    status: str
    computed_status: str
    is_active: bool
    is_frozen: bool
    time_remaining: int | None
    time_until_start: int | None
    allow_registration: bool
    max_team_size: int
    flag_format: str | None
    settings: dict[str, Any]
    created_at: str
    updated_at: str


class ExtendCompetitionRequest(BaseModel):
    """Extend competition request."""
    minutes: int


def competition_to_response(comp: Competition) -> CompetitionResponse:
    """Convert Competition model to response."""
    return CompetitionResponse(
        id=str(comp.id),
        name=comp.name,
        description=comp.description,
        start_time=comp.start_time.isoformat(),
        end_time=comp.end_time.isoformat(),
        freeze_time=comp.freeze_time.isoformat() if comp.freeze_time else None,
        status=comp.status,
        computed_status=comp.computed_status.value,
        is_active=comp.is_active,
        is_frozen=comp.is_frozen,
        time_remaining=comp.time_remaining,
        time_until_start=comp.time_until_start,
        allow_registration=comp.allow_registration,
        max_team_size=comp.max_team_size,
        flag_format=comp.flag_format,
        settings=comp.settings,
        created_at=comp.created_at.isoformat(),
        updated_at=comp.updated_at.isoformat(),
    )


@router.get("", response_model=list[CompetitionResponse])
async def list_competitions(
    admin: Annotated[Team, Depends(get_admin_team)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """List all competitions."""
    result = await db.execute(
        select(Competition).order_by(Competition.start_time.desc())
    )
    competitions = result.scalars().all()
    
    return [competition_to_response(c) for c in competitions]


@router.get("/active", response_model=CompetitionResponse | None)
async def get_active_competition(
    admin: Annotated[Team, Depends(get_admin_team)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Get the currently active competition."""
    result = await db.execute(
        select(Competition).where(Competition.is_active == True)  # noqa: E712
    )
    competition = result.scalar_one_or_none()
    
    if not competition:
        return None
    
    return competition_to_response(competition)


@router.post("", response_model=CompetitionResponse, status_code=status.HTTP_201_CREATED)
async def create_competition(
    request: CompetitionCreateRequest,
    admin: Annotated[Team, Depends(get_admin_team)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Create a new competition."""
    # Validate times
    if request.end_time <= request.start_time:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="End time must be after start time",
        )
    
    if request.freeze_time:
        if request.freeze_time <= request.start_time:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Freeze time must be after start time",
            )
        if request.freeze_time > request.end_time:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Freeze time must be before end time",
            )
    
    competition = Competition(
        name=request.name,
        description=request.description,
        start_time=request.start_time,
        end_time=request.end_time,
        freeze_time=request.freeze_time,
        allow_registration=request.allow_registration,
        max_team_size=request.max_team_size,
        flag_format=request.flag_format,
        settings=request.settings,
        status=CompetitionStatus.DRAFT.value,
        is_active=False,
    )
    
    db.add(competition)
    await db.commit()
    await db.refresh(competition)
    
    logger.info(f"Admin {admin.name} created competition '{competition.name}'")
    
    return competition_to_response(competition)


@router.get("/{competition_id}", response_model=CompetitionResponse)
async def get_competition(
    competition_id: UUID,
    admin: Annotated[Team, Depends(get_admin_team)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Get a specific competition by ID."""
    competition = await db.get(Competition, competition_id)
    
    if not competition:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Competition not found",
        )
    
    return competition_to_response(competition)


@router.put("/{competition_id}", response_model=CompetitionResponse)
async def update_competition(
    competition_id: UUID,
    request: CompetitionUpdateRequest,
    admin: Annotated[Team, Depends(get_admin_team)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Update a competition."""
    competition = await db.get(Competition, competition_id)
    
    if not competition:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Competition not found",
        )
    
    # Update fields
    if request.name is not None:
        competition.name = request.name
    if request.description is not None:
        competition.description = request.description
    if request.start_time is not None:
        competition.start_time = request.start_time
    if request.end_time is not None:
        competition.end_time = request.end_time
    if request.freeze_time is not None:
        competition.freeze_time = request.freeze_time
    if request.status is not None:
        valid_statuses = [s.value for s in CompetitionStatus]
        if request.status not in valid_statuses:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid status. Must be one of: {', '.join(valid_statuses)}",
            )
        competition.status = request.status
    if request.allow_registration is not None:
        competition.allow_registration = request.allow_registration
    if request.max_team_size is not None:
        competition.max_team_size = request.max_team_size
    if request.flag_format is not None:
        competition.flag_format = request.flag_format
    if request.settings is not None:
        competition.settings = request.settings
    
    await db.commit()
    await db.refresh(competition)
    
    logger.info(f"Admin {admin.name} updated competition '{competition.name}'")
    
    return competition_to_response(competition)


@router.post("/{competition_id}/activate", response_model=CompetitionResponse)
async def activate_competition(
    competition_id: UUID,
    admin: Annotated[Team, Depends(get_admin_team)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Activate a competition (deactivates others)."""
    competition = await db.get(Competition, competition_id)
    
    if not competition:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Competition not found",
        )
    
    # Deactivate all other competitions
    result = await db.execute(
        select(Competition).where(Competition.is_active == True)  # noqa: E712
    )
    active_competitions = result.scalars().all()
    
    for c in active_competitions:
        c.is_active = False
    
    # Activate this one
    competition.is_active = True
    competition.status = CompetitionStatus.UPCOMING.value
    
    await db.commit()
    await db.refresh(competition)
    
    logger.info(f"Admin {admin.name} activated competition '{competition.name}'")
    
    return competition_to_response(competition)


@router.post("/{competition_id}/deactivate", response_model=CompetitionResponse)
async def deactivate_competition(
    competition_id: UUID,
    admin: Annotated[Team, Depends(get_admin_team)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Deactivate a competition."""
    competition = await db.get(Competition, competition_id)
    
    if not competition:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Competition not found",
        )
    
    competition.is_active = False
    
    await db.commit()
    await db.refresh(competition)
    
    logger.info(f"Admin {admin.name} deactivated competition '{competition.name}'")
    
    return competition_to_response(competition)


@router.post("/{competition_id}/extend", response_model=CompetitionResponse)
async def extend_competition(
    competition_id: UUID,
    request: ExtendCompetitionRequest,
    admin: Annotated[Team, Depends(get_admin_team)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Extend a competition's end time."""
    competition = await db.get(Competition, competition_id)
    
    if not competition:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Competition not found",
        )
    
    if request.minutes <= 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Extension time must be positive",
        )
    
    old_end_time = competition.end_time
    competition.end_time = competition.end_time + timedelta(minutes=request.minutes)
    
    # Also extend freeze time if set
    if competition.freeze_time:
        competition.freeze_time = competition.freeze_time + timedelta(minutes=request.minutes)
    
    await db.commit()
    await db.refresh(competition)
    
    logger.info(
        f"Admin {admin.name} extended competition '{competition.name}' "
        f"by {request.minutes} minutes (from {old_end_time} to {competition.end_time})"
    )
    
    return competition_to_response(competition)


@router.post("/{competition_id}/pause", response_model=CompetitionResponse)
async def pause_competition(
    competition_id: UUID,
    admin: Annotated[Team, Depends(get_admin_team)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Pause a running competition."""
    competition = await db.get(Competition, competition_id)
    
    if not competition:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Competition not found",
        )
    
    if competition.computed_status != CompetitionStatus.RUNNING:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Can only pause a running competition",
        )
    
    competition.status = CompetitionStatus.PAUSED.value
    
    await db.commit()
    await db.refresh(competition)
    
    logger.info(f"Admin {admin.name} paused competition '{competition.name}'")
    
    return competition_to_response(competition)


@router.post("/{competition_id}/resume", response_model=CompetitionResponse)
async def resume_competition(
    competition_id: UUID,
    admin: Annotated[Team, Depends(get_admin_team)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Resume a paused competition."""
    competition = await db.get(Competition, competition_id)
    
    if not competition:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Competition not found",
        )
    
    if competition.status != CompetitionStatus.PAUSED.value:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Can only resume a paused competition",
        )
    
    competition.status = CompetitionStatus.RUNNING.value
    
    await db.commit()
    await db.refresh(competition)
    
    logger.info(f"Admin {admin.name} resumed competition '{competition.name}'")
    
    return competition_to_response(competition)


@router.delete("/{competition_id}")
async def delete_competition(
    competition_id: UUID,
    admin: Annotated[Team, Depends(get_admin_team)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Delete a competition (only if it's a draft or has no submissions)."""
    competition = await db.get(Competition, competition_id)
    
    if not competition:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Competition not found",
        )
    
    if competition.status not in [CompetitionStatus.DRAFT.value]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Can only delete draft competitions. Archive ended competitions instead.",
        )
    
    await db.delete(competition)
    await db.commit()
    
    logger.info(f"Admin {admin.name} deleted competition '{competition.name}'")
    
    return {"status": "success", "message": f"Competition '{competition.name}' has been deleted"}
