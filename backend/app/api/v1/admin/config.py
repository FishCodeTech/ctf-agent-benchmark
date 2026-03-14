"""System configuration management API."""

import json
import logging
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_admin_team
from app.core.database import get_db
from app.models.config import SystemConfig
from app.models.team import Team

logger = logging.getLogger(__name__)


def parse_config_value(value: Any) -> dict[str, Any]:
    """Parse config value - handles both dict and JSON string."""
    if isinstance(value, dict):
        return value
    if isinstance(value, str):
        try:
            return json.loads(value)
        except json.JSONDecodeError:
            return {"value": value}
    return {"value": value}

router = APIRouter(prefix="/config", tags=["admin-config"])


class ConfigResponse(BaseModel):
    """Configuration response."""
    key: str
    value: dict[str, Any]
    category: str
    description: str | None
    updated_at: str


class ConfigUpdateRequest(BaseModel):
    """Configuration update request."""
    value: dict[str, Any]


class ConfigListResponse(BaseModel):
    """Configuration list response."""
    configs: list[ConfigResponse]
    total: int


@router.get("", response_model=ConfigListResponse)
async def list_configs(
    admin: Annotated[Team, Depends(get_admin_team)],
    db: Annotated[AsyncSession, Depends(get_db)],
    category: str | None = None,
):
    """List all system configurations."""
    query = select(SystemConfig)
    
    if category:
        query = query.where(SystemConfig.category == category)
    
    query = query.order_by(SystemConfig.category, SystemConfig.key)
    
    result = await db.execute(query)
    configs = result.scalars().all()
    
    return ConfigListResponse(
        configs=[
            ConfigResponse(
                key=c.key,
                value=parse_config_value(c.value),
                category=c.category,
                description=c.description,
                updated_at=c.updated_at.isoformat(),
            )
            for c in configs
        ],
        total=len(configs),
    )


@router.get("/{key}", response_model=ConfigResponse)
async def get_config(
    key: str,
    admin: Annotated[Team, Depends(get_admin_team)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Get a specific configuration by key."""
    result = await db.execute(
        select(SystemConfig).where(SystemConfig.key == key)
    )
    config = result.scalar_one_or_none()
    
    if not config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Configuration '{key}' not found",
        )
    
    return ConfigResponse(
        key=config.key,
        value=parse_config_value(config.value),
        category=config.category,
        description=config.description,
        updated_at=config.updated_at.isoformat(),
    )


@router.put("/{key}", response_model=ConfigResponse)
async def update_config(
    key: str,
    request: ConfigUpdateRequest,
    admin: Annotated[Team, Depends(get_admin_team)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Update a configuration value."""
    result = await db.execute(
        select(SystemConfig).where(SystemConfig.key == key)
    )
    config = result.scalar_one_or_none()
    
    if not config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Configuration '{key}' not found",
        )
    
    config.value = request.value
    config.updated_by = admin.id
    
    await db.commit()
    await db.refresh(config)
    
    logger.info(f"Admin {admin.name} updated config '{key}'")
    
    return ConfigResponse(
        key=config.key,
        value=parse_config_value(config.value),
        category=config.category,
        description=config.description,
        updated_at=config.updated_at.isoformat(),
    )


# Helper function to get config value (for use in other modules)
async def get_config_value(db: AsyncSession, key: str, default: Any = None) -> Any:
    """Get a configuration value by key."""
    result = await db.execute(
        select(SystemConfig).where(SystemConfig.key == key)
    )
    config = result.scalar_one_or_none()
    
    if not config:
        return default
    
    return parse_config_value(config.value)
