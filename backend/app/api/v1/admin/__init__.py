"""Admin API module."""

from fastapi import APIRouter

from app.api.v1.admin import config, challenges, users, competition, stats

router = APIRouter(prefix="/admin", tags=["admin"])

router.include_router(config.router)
router.include_router(challenges.router)
router.include_router(users.router)
router.include_router(competition.router)
router.include_router(stats.router)
