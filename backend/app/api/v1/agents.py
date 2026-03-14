"""Agents API endpoints - for deploying and managing agent containers."""

import logging
from datetime import datetime, timezone
from typing import Annotated, Any
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_team
from app.core.config import settings
from app.core.database import get_db
from app.models.team import Team

import docker
from docker.errors import NotFound, APIError

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/agents", tags=["agents"])

# Track running agents: {team_id: {run_id, container_id, started_at, image}}
_running_agents: dict[str, dict[str, Any]] = {}


class DeployAgentRequest(BaseModel):
    """Deploy agent request."""
    agent_image: str  # Format: repo:tag


class DeployAgentResponse(BaseModel):
    """Deploy agent response."""
    run_id: str
    status: str
    message: str
    ws_url: str


class AgentStatusResponse(BaseModel):
    """Agent status response."""
    running: bool
    run_id: str | None = None
    container_id: str | None = None
    status: str | None = None
    started_at: str | None = None
    stopped_at: str | None = None
    image: str | None = None
    exit_code: int | None = None
    error: str | None = None
    logs_tail: str | None = None  # Last few lines of logs for debugging


def get_docker_client():
    """Get Docker client."""
    return docker.DockerClient(base_url="unix:///var/run/docker.sock")


def _get_or_create_agent_network(client, team_id: str) -> str:
    """Get or create a network for agent containers."""
    network_name = f"agent-{team_id[:8]}-net"
    
    try:
        client.networks.get(network_name)
        logger.info(f"Using existing network: {network_name}")
        return network_name
    except NotFound:
        try:
            client.networks.create(
                name=network_name,
                driver="bridge",
                internal=False,  # Allow external access for agent to reach platform and targets
                labels={
                    "team_id": team_id,
                    "created_by": "benchmark-platform",
                },
            )
            logger.info(f"Created network: {network_name}")
            return network_name
        except APIError as e:
            logger.error(f"Failed to create network: {e}")
            raise


@router.post("/deploy", response_model=DeployAgentResponse)
async def deploy_agent(
    request: DeployAgentRequest,
    current_team: Annotated[Team, Depends(get_current_team)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Deploy an agent container to solve all challenges autonomously."""
    team_id = str(current_team.id)
    
    # Check if agent is already running
    if team_id in _running_agents:
        existing = _running_agents[team_id]
        
        # If running, return status
        if existing.get("status") != "exited":
            client = get_docker_client()
            try:
                container = client.containers.get(existing["container_id"])
                if container.status == "running":
                    return DeployAgentResponse(
                        run_id=existing["run_id"],
                        status="already_running",
                        message="Agent is already running. Stop it first to deploy a new one.",
                        ws_url=f"/ws/agent-logs/{existing['run_id']}",
                    )
            except NotFound:
                pass
        
        # Cleanup old container if exists
        if "container_id" in existing:
            client = get_docker_client()
            try:
                container = client.containers.get(existing["container_id"])
                container.remove(force=True)
                logger.info(f"Removed old container: {existing['container_id'][:12]}")
            except NotFound:
                pass
            except Exception as e:
                logger.warning(f"Failed to remove old container: {e}")
                
    # Generate run ID
    run_id = f"agent-{team_id[:8]}-{uuid4().hex[:8]}"
    
    client = get_docker_client()
    
    # Get or create network
    network_name = _get_or_create_agent_network(client, team_id)
    
    # Connect to platform network too (for MCP access)
    try:
        platform_network = client.networks.get(settings.DOCKER_NETWORK_NAME)
    except NotFound:
        platform_network = client.networks.create(
            name=settings.DOCKER_NETWORK_NAME,
            driver="bridge",
            internal=False,
        )
    
    # Prepare environment
    api_token = current_team.api_token
    if not api_token:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Team does not have an API token. Please generate one first.",
        )
    
    # Determine the image name
    # In development, images may be local or use localhost:5000
    # In production (Docker Compose), images use registry:5000
    agent_image = request.agent_image
    
    from urllib.parse import urlparse
    registry_host = urlparse(settings.REGISTRY_URL).netloc or urlparse(settings.REGISTRY_URL).path

    image_to_use = agent_image
    try:
        client.images.get(agent_image)
        logger.info(f"Using local image: {agent_image}")
    except docker.errors.ImageNotFound:
        registry_image = f"{registry_host}/{agent_image}"
        try:
            client.images.pull(registry_image)
            image_to_use = registry_image
            logger.info(f"Pulled image from registry: {registry_image}")
        except Exception as e:
            logger.warning(f"Failed to pull from {registry_host}: {e}")
            # Fallback: try Docker Compose internal name
            internal_image = f"registry:5000/{agent_image}"
            try:
                client.images.pull(internal_image)
                image_to_use = internal_image
                logger.info(f"Pulled image from internal registry: {internal_image}")
            except Exception as e2:
                logger.error(f"Failed to pull image: {e2}")
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Image not found: {agent_image}. Make sure you've pushed it to the registry.",
                )
    
    try:
        # Start the agent container
        container = client.containers.run(
            image=image_to_use,
            name=f"agent-run-{run_id}",
            detach=True,
            network=network_name,
            hostname="agent",
            environment={
                "MCP_SERVER_URL": settings.AGENT_MCP_SERVER_URL,
                "API_TOKEN": api_token,
                "RUN_ID": run_id,
                "TEAM_ID": team_id,
            },
            # Add extra_hosts for Linux compatibility (host.docker.internal)
            extra_hosts={
                "host.docker.internal": "host-gateway",
            },
            labels={
                "run_id": run_id,
                "team_id": team_id,
                "role": "agent",
                "created_by": "benchmark-platform",
            },
            mem_limit=settings.AGENT_MEM_LIMIT,
            cpu_period=settings.AGENT_CPU_PERIOD,
            cpu_quota=settings.AGENT_CPU_QUOTA,
        )
        
        # Connect container to platform network
        platform_network.connect(container, aliases=["agent"])
        
        logger.info(f"Started agent container: {container.id[:12]} for team {team_id}")
        
        # Track the running agent
        _running_agents[team_id] = {
            "run_id": run_id,
            "container_id": container.id,
            "started_at": datetime.now(timezone.utc).isoformat(),
            "image": request.agent_image,
        }
        
        # Start log streaming in background thread (non-blocking)
        _start_log_streaming(run_id, container.id)
        
        return DeployAgentResponse(
            run_id=run_id,
            status="running",
            message="Agent deployed successfully. Check logs for progress.",
            ws_url=f"/ws/agent-logs/{run_id}",
        )
        
    except HTTPException:
        # Re-raise HTTP exceptions (like image not found from above)
        raise
    except Exception as e:
        logger.error(f"Failed to deploy agent: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to deploy agent: {e}",
        )


@router.get("/status", response_model=AgentStatusResponse)
async def get_agent_status(
    current_team: Annotated[Team, Depends(get_current_team)],
):
    """Get current agent status for the team."""
    team_id = str(current_team.id)
    
    if team_id not in _running_agents:
        return AgentStatusResponse(running=False)
    
    agent_info = _running_agents[team_id]
    client = get_docker_client()
    
    # If we already marked it as exited, return the stored info
    if agent_info.get("status") == "exited":
        return AgentStatusResponse(
            running=False,
            run_id=agent_info["run_id"],
            container_id=agent_info.get("container_id", "")[:12],
            status="exited",
            started_at=agent_info["started_at"],
            stopped_at=agent_info.get("stopped_at"),
            image=agent_info["image"],
            exit_code=agent_info.get("exit_code"),
            error=agent_info.get("error"),
            logs_tail=agent_info.get("logs_tail"),
        )
    
    try:
        container = client.containers.get(agent_info["container_id"])
        container.reload()  # Refresh container state
        container_status = container.status
        is_running = container_status == "running"
        
        if not is_running:
            # Container stopped, update our state but DON'T remove container yet
            state = container.attrs.get("State", {})
            exit_code = state.get("ExitCode", -1)
            error_msg = state.get("Error", "")
            finished_at = state.get("FinishedAt")
            
            # Get last 100 lines of logs
            try:
                logs_tail = container.logs(tail=100, timestamps=False).decode("utf-8", errors="replace")
            except Exception:
                logs_tail = None
            
            # Update internal state to exited
            agent_info.update({
                "status": "exited",
                "stopped_at": finished_at,
                "exit_code": exit_code,
                "error": error_msg,
                "logs_tail": logs_tail
            })
            
            return AgentStatusResponse(
                running=False,
                run_id=agent_info["run_id"],
                container_id=agent_info["container_id"][:12],
                status="exited",
                started_at=agent_info["started_at"],
                stopped_at=finished_at,
                image=agent_info["image"],
                exit_code=exit_code,
                error=error_msg if error_msg else None,
                logs_tail=logs_tail,
            )
        
        return AgentStatusResponse(
            running=True,
            run_id=agent_info["run_id"],
            container_id=agent_info["container_id"][:12],
            status=container_status,
            started_at=agent_info["started_at"],
            image=agent_info["image"],
        )
    except NotFound:
        # Container was removed externally
        # Mark as exited with unknown error
        agent_info.update({
            "status": "exited",
            "error": "Container removed externally",
            "exit_code": -1
        })
        return AgentStatusResponse(
            running=False,
            run_id=agent_info["run_id"],
            status="exited",
            started_at=agent_info["started_at"],
            image=agent_info["image"],
            exit_code=-1,
            error="Container removed externally"
        )


@router.post("/stop")
async def stop_agent(
    current_team: Annotated[Team, Depends(get_current_team)],
):
    """Stop the running agent container."""
    team_id = str(current_team.id)
    
    if team_id not in _running_agents:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No running agent found for this team.",
        )
    
    agent_info = _running_agents[team_id]
    client = get_docker_client()
    
    try:
        container = client.containers.get(agent_info["container_id"])
        container.stop(timeout=10)
        container.remove(force=True)
        logger.info(f"Stopped agent container: {agent_info['container_id'][:12]}")
    except NotFound:
        pass
    except Exception as e:
        logger.error(f"Error stopping container: {e}")
    
    # Clean up state
    del _running_agents[team_id]
    
    return {"status": "stopped", "message": "Agent stopped successfully"}


@router.get("/logs/{run_id}")
async def get_agent_logs(
    run_id: str,
    current_team: Annotated[Team, Depends(get_current_team)],
    tail: int = 100,
):
    """Get recent logs from the agent container."""
    team_id = str(current_team.id)
    
    if team_id not in _running_agents:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No running agent found for this team.",
        )
    
    agent_info = _running_agents[team_id]
    
    if agent_info["run_id"] != run_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Run ID does not match current agent.",
        )
    
    client = get_docker_client()
    
    try:
        container = client.containers.get(agent_info["container_id"])
        logs = container.logs(tail=tail, timestamps=True).decode("utf-8", errors="replace")
        return {"logs": logs}
    except NotFound:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Agent container not found.",
        )


def _stream_agent_logs_sync(run_id: str, container_id: str):
    """Stream agent logs to Redis (runs in a separate thread)."""
    import redis
    
    try:
        redis_client = redis.from_url(settings.REDIS_URL)
        client = get_docker_client()
        
        container = client.containers.get(container_id)
        
        # Stream logs (blocking operation)
        for log_line in container.logs(stream=True, follow=True, timestamps=True):
            if isinstance(log_line, bytes):
                log_line = log_line.decode("utf-8", errors="replace")
            
            # Publish to Redis channel (synchronous)
            redis_client.publish(f"agent-logs:{run_id}", log_line)
        
        # Container exited
        redis_client.publish(f"agent-logs:{run_id}", "[SYSTEM] Agent container exited")
        redis_client.close()
        
    except Exception as e:
        logger.error(f"Error streaming agent logs: {e}")


def _start_log_streaming(run_id: str, container_id: str):
    """Start log streaming in a background thread."""
    import threading
    
    thread = threading.Thread(
        target=_stream_agent_logs_sync,
        args=(run_id, container_id),
        daemon=True,  # Thread will be killed when main process exits
    )
    thread.start()
    logger.info(f"Started log streaming thread for {run_id}")
