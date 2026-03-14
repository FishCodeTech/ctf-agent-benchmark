"""Dynamic scoring service for CTF challenges."""

import logging
from datetime import datetime, timezone

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.challenge import Challenge
from app.models.submission import Submission

logger = logging.getLogger(__name__)


class ScoringService:
    """Dynamic scoring calculation service."""

    @staticmethod
    def calculate_score(
        base_score: int = 100,
        bonus_score: int = 400,
        decay_factor: float = 0.1,
        solve_count: int = 0,
    ) -> int:
        """
        Dynamic scoring formula:
        Score = BaseScore + BonusScore / (DecayFactor × SolveCount + 1)

        Examples (base=100, bonus=400, decay=0.1):
        - solve_count=0 → 500 points
        - solve_count=1 → 464 points
        - solve_count=5 → 367 points
        - solve_count=10 → 300 points
        - solve_count=50 → 167 points
        """
        score = base_score + bonus_score / (decay_factor * solve_count + 1)
        return int(round(score))

    async def record_solve(
        self,
        db: AsyncSession,
        team_id: str,
        challenge_id: str,
        match_id: str | None = None,
    ) -> dict:
        """Record a successful solve."""
        from uuid import UUID

        team_uuid = UUID(team_id)
        challenge_uuid = UUID(challenge_id)

        # Check if already solved
        existing = await db.execute(
            select(Submission).where(
                Submission.team_id == team_uuid,
                Submission.challenge_id == challenge_uuid,
                Submission.status == "solved",
            )
        )
        if existing.scalar_one_or_none():
            return {"success": False, "reason": "already_solved"}

        # Get challenge info
        challenge = await db.get(Challenge, challenge_uuid)
        if not challenge:
            return {"success": False, "reason": "challenge_not_found"}

        # Calculate score
        current_solve_count = challenge.solve_count
        score = self.calculate_score(
            base_score=challenge.base_score,
            bonus_score=challenge.bonus_score,
            decay_factor=challenge.decay_factor,
            solve_count=current_solve_count,
        )

        # Check for first blood
        is_first_blood = current_solve_count == 0

        # Create submission record
        submission = Submission(
            team_id=team_uuid,
            challenge_id=challenge_uuid,
            match_id=match_id,
            status="solved",
            score=score,
            first_blood=is_first_blood,
            submitted_at=datetime.now(timezone.utc),
        )
        db.add(submission)

        # Update challenge solve count
        challenge.solve_count += 1

        await db.commit()

        logger.info(
            f"Team {team_id} solved challenge {challenge_id} for {score} points"
            + (" (First Blood!)" if is_first_blood else "")
        )

        return {
            "success": True,
            "score": score,
            "first_blood": is_first_blood,
            "total_solves": current_solve_count + 1,
        }

    async def get_leaderboard(self, db: AsyncSession, limit: int = 100) -> list[dict]:
        """
        Get the leaderboard.
        Sorting rules:
        1. Total score (descending)
        2. Last submission time (ascending)
        """
        query = text(
            """
            SELECT
                t.id AS team_id,
                t.name AS team_name,
                COUNT(s.id) AS solve_count,
                COALESCE(SUM(s.score), 0) AS total_score,
                MAX(s.submitted_at) AS last_submission
            FROM teams t
            LEFT JOIN submissions s ON t.id = s.team_id AND s.status = 'solved'
            GROUP BY t.id, t.name
            ORDER BY
                total_score DESC,
                last_submission ASC NULLS LAST
            LIMIT :limit
        """
        )

        result = await db.execute(query, {"limit": limit})

        return [
            {
                "rank": idx + 1,
                "team_id": str(row.team_id),
                "team_name": row.team_name,
                "solve_count": row.solve_count,
                "total_score": row.total_score,
                "last_submission": row.last_submission.isoformat() if row.last_submission else None,
            }
            for idx, row in enumerate(result.fetchall())
        ]

    async def get_first_bloods(self, db: AsyncSession) -> list[dict]:
        """Get all first blood submissions."""
        query = text(
            """
            SELECT
                s.id,
                t.name AS team_name,
                c.name AS challenge_name,
                c.category,
                s.score,
                s.submitted_at
            FROM submissions s
            JOIN teams t ON s.team_id = t.id
            JOIN challenges c ON s.challenge_id = c.id
            WHERE s.first_blood = TRUE
            ORDER BY s.submitted_at DESC
        """
        )

        result = await db.execute(query)

        return [
            {
                "id": str(row.id),
                "team_name": row.team_name,
                "challenge_name": row.challenge_name,
                "category": row.category,
                "score": row.score,
                "submitted_at": row.submitted_at.isoformat(),
            }
            for row in result.fetchall()
        ]


# Global service instance
scoring_service = ScoringService()


def get_scoring_service() -> ScoringService:
    """Get the global scoring service instance."""
    return scoring_service
