"""Competition service for checking competition status and rules."""

import logging
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.competition import Competition, CompetitionStatus

logger = logging.getLogger(__name__)


class CompetitionService:
    """Service for managing competition state and rules."""

    async def get_active_competition(self, db: AsyncSession) -> Competition | None:
        """Get the currently active competition."""
        result = await db.execute(
            select(Competition).where(Competition.is_active == True)  # noqa: E712
        )
        return result.scalar_one_or_none()

    async def check_can_solve(self, db: AsyncSession) -> tuple[bool, str]:
        """Check if solving is allowed.
        
        Returns:
            Tuple of (allowed, error_message)
        """
        competition = await self.get_active_competition(db)
        
        if not competition:
            # No active competition, allow solving (practice mode)
            return True, ""
        
        return competition.can_solve()

    async def is_frozen(self, db: AsyncSession) -> bool:
        """Check if the leaderboard is frozen."""
        competition = await self.get_active_competition(db)
        
        if not competition:
            return False
        
        return competition.is_frozen

    async def get_competition_info(self, db: AsyncSession) -> dict[str, Any]:
        """Get current competition info for public API."""
        competition = await self.get_active_competition(db)
        
        if not competition:
            return {
                "active": False,
                "mode": "practice",
                "message": "No active competition. Practice mode is enabled.",
            }
        
        computed_status = competition.computed_status
        
        info = {
            "active": True,
            "name": competition.name,
            "description": competition.description,
            "status": computed_status.value,
            "is_frozen": competition.is_frozen,
        }
        
        if computed_status == CompetitionStatus.UPCOMING:
            info["time_until_start"] = competition.time_until_start
            info["start_time"] = competition.start_time.isoformat()
            info["message"] = "Competition has not started yet."
        elif computed_status == CompetitionStatus.RUNNING:
            info["time_remaining"] = competition.time_remaining
            info["end_time"] = competition.end_time.isoformat()
            if competition.is_frozen:
                info["message"] = "Leaderboard is frozen. Your submissions are still being recorded."
            else:
                info["message"] = "Competition is running."
        elif computed_status == CompetitionStatus.PAUSED:
            info["message"] = "Competition is paused."
        elif computed_status == CompetitionStatus.ENDED:
            info["end_time"] = competition.end_time.isoformat()
            info["message"] = "Competition has ended."
        else:
            info["message"] = f"Competition status: {computed_status.value}"
        
        return info


# Global service instance
competition_service = CompetitionService()


def get_competition_service() -> CompetitionService:
    """Get the global competition service instance."""
    return competition_service
