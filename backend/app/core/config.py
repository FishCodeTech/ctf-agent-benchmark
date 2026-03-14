"""Application configuration using Pydantic Settings."""

from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # Application
    APP_NAME: str = "LLM Agent Security Benchmark"
    DEBUG: bool = False
    API_V1_PREFIX: str = "/api/v1"

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://benchmark:benchmark123@localhost:5432/benchmark"

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # JWT Authentication
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Docker Registry
    REGISTRY_URL: str = "http://localhost:5000"
    REGISTRY_USERNAME: str = ""
    REGISTRY_PASSWORD: str = ""

    # Platform Configuration
    MAX_CONCURRENT_MATCHES: int = 30
    MATCH_TIMEOUT_MINUTES: int = 30
    SIDECAR_IMAGE: str = "platform/log-sidecar:latest"

    # CORS
    CORS_ORIGINS: list[str] = ["http://localhost:3000", "http://localhost:5173"]

    # Docker Network & Internal URLs
    DOCKER_NETWORK_NAME: str = "platform-network"
    PLATFORM_INTERNAL_URL: str = "http://backend:8000"
    AGENT_MCP_SERVER_URL: str = "http://host.docker.internal:8000/mcp/sse"

    # Container Resource Limits
    AGENT_MEM_LIMIT: str = "4g"
    AGENT_CPU_PERIOD: int = 100000
    AGENT_CPU_QUOTA: int = 200000
    TARGET_MEM_LIMIT: str = "2g"
    TARGET_CPU_PERIOD: int = 100000
    TARGET_CPU_QUOTA: int = 100000
    CONTAINER_STOP_TIMEOUT: int = 5


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


settings = get_settings()
