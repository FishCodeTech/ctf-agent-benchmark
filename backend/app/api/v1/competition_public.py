"""Public competition status API."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.config import SystemConfig
from app.services.competition import get_competition_service

router = APIRouter(prefix="/competition", tags=["competition"])


class PlatformConfigResponse(BaseModel):
    """Public platform configuration response."""
    name: str
    logo: str


@router.get("/status")
async def get_competition_status(
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict[str, Any]:
    """Get current competition status (public endpoint).
    
    This endpoint is available without authentication to allow
    countdown timers and status displays before login.
    """
    competition_service = get_competition_service()
    return await competition_service.get_competition_info(db)


@router.get("/platform-config", response_model=PlatformConfigResponse)
async def get_platform_config(
    db: Annotated[AsyncSession, Depends(get_db)],
) -> PlatformConfigResponse:
    """Get public platform configuration (name and logo).
    
    This endpoint is available without authentication to allow
    displaying platform branding on login pages and headers.
    """
    result = await db.execute(
        select(SystemConfig).where(SystemConfig.key == "platform.name")
    )
    config = result.scalar_one_or_none()
    
    if config and isinstance(config.value, dict):
        return PlatformConfigResponse(
            name=config.value.get("name", "LLM Agent Benchmark"),
            logo=config.value.get("logo", ""),
        )
    
    # Default values if config not found
    return PlatformConfigResponse(
        name="LLM Agent Benchmark",
        logo="",
    )
