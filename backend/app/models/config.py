"""System configuration model for dynamic platform settings."""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import String, Text, DateTime
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, generate_uuid
from app.core.config import settings


class SystemConfig(Base, TimestampMixin):
    """System configuration - key-value storage for platform settings.
    
    Categories:
    - docker: Docker host, registry, resource limits
    - platform: Platform name, registration, limits
    - network: External URLs, MCP endpoint
    - competition: Competition-related defaults
    """

    __tablename__ = "system_configs"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=generate_uuid,
    )
    key: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    value: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    category: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    updated_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)

    def __repr__(self) -> str:
        return f"<SystemConfig {self.key}>"


def get_default_configs() -> list[dict]:
    """Build default configs from settings to avoid hardcoded URLs."""
    return [
        # Docker configurations
        {
            "key": "docker.host",
            "value": {"url": "unix:///var/run/docker.sock"},
            "category": "docker",
            "description": "Docker host connection URL",
        },
        {
            "key": "docker.registry",
            "value": {
                "url": settings.REGISTRY_URL,
                "username": settings.REGISTRY_USERNAME,
                "password": settings.REGISTRY_PASSWORD,
            },
            "category": "docker",
            "description": "Docker registry configuration",
        },
        {
            "key": "docker.resources.default",
            "value": {
                "cpu_limit": settings.AGENT_CPU_QUOTA // settings.AGENT_CPU_PERIOD,
                "memory_limit": settings.AGENT_MEM_LIMIT,
                "timeout_minutes": settings.MATCH_TIMEOUT_MINUTES,
            },
            "category": "docker",
            "description": "Default container resource limits",
        },
        {
            "key": "docker.sidecar_image",
            "value": {"image": settings.SIDECAR_IMAGE},
            "category": "docker",
            "description": "Sidecar image for log collection",
        },
        # Platform configurations
        {
            "key": "platform.name",
            "value": {"name": settings.APP_NAME, "logo": ""},
            "category": "platform",
            "description": "Platform branding",
        },
        {
            "key": "platform.registration",
            "value": {"enabled": True, "require_approval": False},
            "category": "platform",
            "description": "User registration settings",
        },
        {
            "key": "platform.limits",
            "value": {"max_concurrent_agents": 1, "max_concurrent_targets": 5},
            "category": "platform",
            "description": "Platform resource limits per team",
        },
        {
            "key": "platform.flag_format",
            "value": {"pattern": r"FLAG\{[a-zA-Z0-9_]+\}"},
            "category": "platform",
            "description": "Flag format validation regex",
        },
        # Network configurations
        {
            "key": "network.external_url",
            "value": {"url": settings.PLATFORM_INTERNAL_URL.replace("backend", "localhost")},
            "category": "network",
            "description": "Platform external URL for debug mode",
        },
        {
            "key": "network.mcp_endpoint",
            "value": {
                "internal": f"{settings.PLATFORM_INTERNAL_URL}/mcp",
                "external": settings.AGENT_MCP_SERVER_URL.replace("/sse", ""),
            },
            "category": "network",
            "description": "MCP server endpoints",
        },
        # Debug mode
        {
            "key": "debug.global_enabled",
            "value": {"enabled": False},
            "category": "debug",
            "description": "Global debug mode switch",
        },
    ]


DEFAULT_CONFIGS = get_default_configs()
