"""Main FastAPI application."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import agents, auth, challenges, images, leaderboard, matches, competition_public
from app.api.v1.admin import router as admin_router
from app.core.config import settings
from app.core.database import init_db
from app.mcp.platform_mcp_server import get_mcp_server
from app.services.docker_scheduler import get_scheduler
from app.websocket.logs import get_log_streamer

# Configure logging
logging.basicConfig(
    level=logging.DEBUG if settings.DEBUG else logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    # Startup
    logger.info("Starting up...")

    # Initialize database
    await init_db()
    logger.info("Database initialized")

    # Start timeout checker
    scheduler = get_scheduler()
    scheduler.start_timeout_checker()
    logger.info("Timeout checker started")

    yield

    # Shutdown
    logger.info("Shutting down...")
    scheduler.stop_timeout_checker()


app = FastAPI(
    title=settings.APP_NAME,
    description="LLM Agent Security Benchmark Platform API",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routers
app.include_router(auth.router, prefix=settings.API_V1_PREFIX)
app.include_router(agents.router, prefix=settings.API_V1_PREFIX)
app.include_router(challenges.router, prefix=settings.API_V1_PREFIX)
app.include_router(matches.router, prefix=settings.API_V1_PREFIX)
app.include_router(images.router, prefix=settings.API_V1_PREFIX)
app.include_router(leaderboard.router, prefix=settings.API_V1_PREFIX)
app.include_router(admin_router, prefix=settings.API_V1_PREFIX)
app.include_router(competition_public.router, prefix=settings.API_V1_PREFIX)

# Mount MCP Server using SSE transport
# This provides standard MCP protocol over HTTP with Server-Sent Events
mcp_server = get_mcp_server()

# Get the SSE Starlette app - it will be mounted at /mcp
# We don't pass mount_path since the app.mount already handles the prefix
mcp_sse_app = mcp_server.sse_app()
app.mount("/mcp", mcp_sse_app)

logger.info("MCP Server mounted at /mcp (SSE transport)")


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "name": settings.APP_NAME,
        "version": "1.0.0",
        "status": "running",
        "mcp_endpoint": "/mcp",
    }


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "healthy"}


@app.get("/mcp/info")
async def mcp_info():
    """Get information about the MCP server and available tools."""
    return {
        "name": "platform-mcp",
        "version": "1.0.0",
        "transport": "sse",
        "endpoint": "/mcp",
        "description": "Platform MCP Server for LLM Agent Benchmark",
        "tools": [
            {
                "name": "list_challenges",
                "description": "Get all available challenges",
                "parameters": ["token"],
            },
            {
                "name": "get_challenge_detail",
                "description": "Get detailed information about a specific challenge",
                "parameters": ["token", "challenge_id"],
            },
            {
                "name": "start_challenge",
                "description": "Start a challenge target container, returns the target URL for HTTP access",
                "parameters": ["token", "challenge_id"],
            },
            {
                "name": "stop_challenge",
                "description": "Stop a running challenge target container",
                "parameters": ["token", "challenge_id"],
            },
            {
                "name": "submit_flag",
                "description": "Submit a flag for verification",
                "parameters": ["token", "challenge_id", "flag"],
            },
            {
                "name": "get_status",
                "description": "Get current status: solved challenges, running targets, total score",
                "parameters": ["token"],
            },
        ],
    }


@app.websocket("/ws/logs/{match_id}")
async def websocket_logs(websocket: WebSocket, match_id: str):
    """WebSocket endpoint for real-time log streaming."""
    log_streamer = get_log_streamer()
    await log_streamer.stream_to_client(websocket, match_id)


@app.websocket("/ws/agent-logs/{run_id}")
async def websocket_agent_logs(websocket: WebSocket, run_id: str):
    """WebSocket endpoint for real-time agent log streaming."""
    import redis.asyncio as redis
    
    await websocket.accept()
    
    client = await redis.from_url(settings.REDIS_URL)
    pubsub = client.pubsub()
    channel = f"agent-logs:{run_id}"
    
    await pubsub.subscribe(channel)
    logger.info(f"Client subscribed to {channel}")
    
    try:
        async for message in pubsub.listen():
            if message["type"] == "message":
                log_data = message["data"]
                if isinstance(log_data, bytes):
                    log_data = log_data.decode("utf-8", errors="replace")
                
                await websocket.send_json({
                    "type": "log",
                    "data": log_data,
                    "run_id": run_id,
                })
    except Exception as e:
        logger.error(f"Error in agent log websocket: {e}")
    finally:
        await pubsub.unsubscribe(channel)
        await client.aclose()
