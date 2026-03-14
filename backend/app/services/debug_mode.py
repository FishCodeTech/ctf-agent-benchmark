"""Debug mode service for managing debug access to challenges."""

import logging
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.challenge import Challenge
from app.models.config import SystemConfig
from app.models.team import Team

logger = logging.getLogger(__name__)


class DebugModeService:
    """Service for managing debug mode access."""

    async def _get_config_value(self, db: AsyncSession, key: str) -> dict[str, Any] | None:
        """Get a configuration value from database."""
        result = await db.execute(
            select(SystemConfig).where(SystemConfig.key == key)
        )
        config = result.scalar_one_or_none()
        return config.value if config else None

    async def is_global_debug_enabled(self, db: AsyncSession) -> bool:
        """Check if global debug mode is enabled."""
        config = await self._get_config_value(db, "debug.global_enabled")
        if not config:
            return False
        return config.get("enabled", False)

    async def is_debug_enabled_for_team(
        self,
        db: AsyncSession,
        team: Team,
    ) -> bool:
        """Check if debug mode is enabled for a specific team.
        
        Debug is enabled if:
        1. Global debug is enabled, OR
        2. Team has debug_enabled flag set (admin-granted)
        """
        # Check global debug first
        if await self.is_global_debug_enabled(db):
            return True
        
        # Check team-specific debug permission
        return team.debug_enabled

    async def is_debug_enabled_for_challenge(
        self,
        db: AsyncSession,
        team: Team,
        challenge: Challenge,
    ) -> bool:
        """Check if debug mode is enabled for a specific team+challenge.
        
        Debug is enabled if:
        1. Team has debug access (global or team-specific), AND
        2. Challenge allows debug mode
        """
        # Check if team has debug access
        if not await self.is_debug_enabled_for_team(db, team):
            return False
        
        # Check if challenge allows debug
        return challenge.allow_debug

    async def get_debug_info(
        self,
        db: AsyncSession,
        team: Team,
        challenge: Challenge | None = None,
    ) -> dict[str, Any]:
        """Get debug mode information for API responses."""
        global_enabled = await self.is_global_debug_enabled(db)
        team_enabled = team.debug_enabled
        
        result = {
            "debug_available": global_enabled or team_enabled,
            "global_debug": global_enabled,
            "team_debug": team_enabled,
        }
        
        if challenge:
            result["challenge_allows_debug"] = challenge.allow_debug
            result["debug_enabled"] = await self.is_debug_enabled_for_challenge(
                db, team, challenge
            )
        
        return result


# Global service instance
debug_mode_service = DebugModeService()


def get_debug_mode_service() -> DebugModeService:
    """Get the global debug mode service instance."""
    return debug_mode_service
