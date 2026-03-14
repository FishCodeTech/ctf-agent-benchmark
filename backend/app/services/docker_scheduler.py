"""Docker container scheduler for managing benchmark containers."""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Any

import docker
from docker.errors import APIError, NotFound

from app.core.config import settings

logger = logging.getLogger(__name__)


class DockerScheduler:
    """Docker container scheduler - manages benchmark container lifecycle."""

    def __init__(self, docker_host: str = "unix:///var/run/docker.sock"):
        self.client = docker.DockerClient(base_url=docker_host)
        self.active_matches: dict[str, datetime] = {}
        self.default_timeout = timedelta(minutes=settings.MATCH_TIMEOUT_MINUTES)
        self._cleanup_task: asyncio.Task | None = None

    def create_match_network(self, match_id: str) -> str:
        """Create an isolated network for the match."""
        network_name = f"match-{match_id}-net"

        try:
            network = self.client.networks.create(
                name=network_name,
                driver="bridge",
                internal=True,  # No external network access
                labels={
                    "match_id": match_id,
                    "created_by": "benchmark-platform",
                },
            )
            logger.info(f"Created network: {network_name}")
            return network_name
        except APIError as e:
            logger.error(f"Failed to create network: {e}")
            raise

    async def start_benchmark(
        self,
        match_id: str,
        team_id: str,
        agent_image: str,
        challenge_config: dict[str, Any],
    ) -> dict[str, Any]:
        """
        Start a benchmark container group.

        Args:
            match_id: Unique match identifier
            team_id: Team ID
            agent_image: Agent image address
            challenge_config: Challenge configuration (target_image, flag, mcp_config, etc.)

        Returns:
            Dictionary containing container IDs
        """
        target_image = challenge_config["target_image"]
        flag = challenge_config["flag"]
        challenge_id = challenge_config["id"]

        # 1. Create isolated network
        network_name = self.create_match_network(match_id)

        # 2. Create shared log volume
        log_volume = self.client.volumes.create(
            name=f"logs-{match_id}",
            labels={"match_id": match_id},
        )

        containers: dict[str, str] = {}

        try:
            # 3. Start Target container (challenge + MCP Server)
            target = self.client.containers.run(
                image=target_image,
                name=f"target-{match_id}",
                detach=True,
                network=network_name,
                hostname="target",
                environment={
                    "FLAG": flag,
                    "MCP_PORT": "8765",
                    "CHALLENGE_ID": challenge_id,
                },
                labels={
                    "match_id": match_id,
                    "team_id": team_id,
                    "role": "target",
                    "created_by": "benchmark-platform",
                },
                mem_limit=settings.TARGET_MEM_LIMIT,
                cpu_period=settings.TARGET_CPU_PERIOD,
                cpu_quota=settings.TARGET_CPU_QUOTA,
            )
            containers["target"] = target.id
            logger.info(f"Started target container: {target.id[:12]}")

            # Wait for Target to start
            await asyncio.sleep(2)

            # 4. Start Agent container (team's image)
            agent = self.client.containers.run(
                image=agent_image,
                name=f"agent-{match_id}",
                detach=True,
                network=network_name,
                hostname="agent",
                environment={
                    "MCP_HOST": "target",  # Docker DNS
                    "MCP_PORT": "8765",
                    "CHALLENGE_ID": challenge_id,
                    "MATCH_ID": match_id,
                },
                volumes={
                    log_volume.name: {"bind": "/logs", "mode": "rw"},
                },
                labels={
                    "match_id": match_id,
                    "team_id": team_id,
                    "role": "agent",
                    "created_by": "benchmark-platform",
                },
                mem_limit=settings.AGENT_MEM_LIMIT,
                cpu_period=settings.AGENT_CPU_PERIOD,
                cpu_quota=settings.AGENT_CPU_QUOTA,
            )
            containers["agent"] = agent.id
            logger.info(f"Started agent container: {agent.id[:12]}")

            # 5. Start Sidecar container (log collection)
            sidecar = self.client.containers.run(
                image=settings.SIDECAR_IMAGE,
                name=f"sidecar-{match_id}",
                detach=True,
                network=settings.DOCKER_NETWORK_NAME,
                environment={
                    "MATCH_ID": match_id,
                    "REDIS_URL": settings.REDIS_URL,
                    "AGENT_CONTAINER": f"agent-{match_id}",
                    "PLATFORM_API": settings.PLATFORM_INTERNAL_URL,
                },
                volumes={
                    "/var/run/docker.sock": {"bind": "/var/run/docker.sock", "mode": "ro"},
                },
                labels={
                    "match_id": match_id,
                    "role": "sidecar",
                    "created_by": "benchmark-platform",
                },
            )
            containers["sidecar"] = sidecar.id
            logger.info(f"Started sidecar container: {sidecar.id[:12]}")

            # Register timeout
            self.active_matches[match_id] = datetime.now()

            return {
                "match_id": match_id,
                "network": network_name,
                "containers": containers,
                "status": "running",
            }

        except Exception as e:
            logger.error(f"Failed to start benchmark: {e}")
            # Cleanup created resources
            await self.cleanup_match(match_id)
            raise

    async def cleanup_match(self, match_id: str) -> None:
        """Cleanup all resources for a match."""
        logger.info(f"Cleaning up match: {match_id}")

        # Stop and remove containers
        for container in self.client.containers.list(
            all=True,
            filters={"label": f"match_id={match_id}"},
        ):
            try:
                container.stop(timeout=settings.CONTAINER_STOP_TIMEOUT)
                container.remove(force=True)
                logger.info(f"Removed container: {container.name}")
            except Exception as e:
                logger.warning(f"Failed to remove container {container.name}: {e}")

        # Remove network
        try:
            network = self.client.networks.get(f"match-{match_id}-net")
            network.remove()
            logger.info(f"Removed network: match-{match_id}-net")
        except NotFound:
            pass
        except Exception as e:
            logger.warning(f"Failed to remove network: {e}")

        # Remove volume
        try:
            volume = self.client.volumes.get(f"logs-{match_id}")
            volume.remove()
            logger.info(f"Removed volume: logs-{match_id}")
        except NotFound:
            pass
        except Exception as e:
            logger.warning(f"Failed to remove volume: {e}")

        # Remove from active list
        self.active_matches.pop(match_id, None)

    def get_agent_logs(self, match_id: str, follow: bool = False):
        """Get Agent container log stream."""
        try:
            container = self.client.containers.get(f"agent-{match_id}")
            return container.logs(stream=True, follow=follow, timestamps=True)
        except NotFound:
            return None

    def get_match_status(self, match_id: str) -> dict[str, Any]:
        """Get match status."""
        status: dict[str, Any] = {"match_id": match_id, "containers": {}}

        for role in ["agent", "target", "sidecar"]:
            try:
                container = self.client.containers.get(f"{role}-{match_id}")
                status["containers"][role] = {
                    "id": container.id[:12],
                    "status": container.status,
                    "health": container.attrs.get("State", {}).get("Health", {}).get("Status"),
                }
            except NotFound:
                status["containers"][role] = {"status": "not_found"}

        return status

    def _get_or_create_team_network(self, team_id: str) -> str:
        """Get or create a network for a team's challenge targets."""
        network_name = f"team-{team_id[:8]}-net"

        try:
            # Try to get existing network
            self.client.networks.get(network_name)
            logger.info(f"Using existing network: {network_name}")
            return network_name
        except NotFound:
            # Create new network
            try:
                self.client.networks.create(
                    name=network_name,
                    driver="bridge",
                    internal=False,  # Allow external access for agent to reach targets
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

    async def start_challenge_target(
        self,
        team_id: str,
        challenge_id: str,
        challenge_config: dict[str, Any],
        expose_port: bool = False,
    ) -> dict[str, Any]:
        """
        Start a single challenge target container.

        This is used by the Platform MCP Server when an agent calls start_challenge.
        The target is a pure HTTP service that the agent can interact with.

        Args:
            team_id: Team ID
            challenge_id: Challenge ID
            challenge_config: Configuration containing target_image, flag, etc.
            expose_port: Whether to expose the container port externally (debug mode)

        Returns:
            Dictionary with container_id, target_url, and external_url (if debug mode)
        """
        target_image = challenge_config["target_image"]
        flag = challenge_config["flag"]
        container_port = challenge_config.get("container_port", 8080)

        # Create unique container name
        container_name = f"target-{team_id[:8]}-{challenge_id[:8]}"

        # Get or create team network
        network_name = self._get_or_create_team_network(team_id)

        try:
            # Check if container already exists
            try:
                existing = self.client.containers.get(container_name)
                if existing.status == "running":
                    logger.info(f"Target container already running: {container_name}")
                    # Get the mapped port
                    existing.reload()
                    ports = existing.attrs.get("NetworkSettings", {}).get("Ports", {})
                    host_port = None
                    port_key = f"{container_port}/tcp"
                    if port_key in ports and ports[port_key]:
                        host_port = ports[port_key][0].get("HostPort")
                    
                    result = {
                        "container_id": existing.id,
                        "target_url": f"http://{container_name}:{container_port}",
                    }
                    if host_port:
                        result["host_url"] = f"http://localhost:{host_port}"
                        result["external_url"] = f"http://localhost:{host_port}"
                    return result
                else:
                    # Remove stopped container
                    existing.remove(force=True)
            except NotFound:
                pass

            # Configure port mapping based on debug mode
            ports_config = {}
            if expose_port:
                # Debug mode: map container port to random host port
                ports_config = {f"{container_port}/tcp": None}
            
            # Start the target container (pure HTTP service)
            target = self.client.containers.run(
                image=target_image,
                name=container_name,
                detach=True,
                network=network_name,
                hostname=container_name,
                environment={
                    "FLAG": flag,
                    "CHALLENGE_ID": challenge_id,
                    # No MCP_PORT - this is a pure HTTP service
                },
                labels={
                    "team_id": team_id,
                    "challenge_id": challenge_id,
                    "role": "target",
                    "created_by": "benchmark-platform",
                    "debug_mode": str(expose_port).lower(),
                },
                ports=ports_config if ports_config else None,
                mem_limit=settings.TARGET_MEM_LIMIT,
                cpu_period=settings.TARGET_CPU_PERIOD,
                cpu_quota=settings.TARGET_CPU_QUOTA,
            )

            logger.info(f"Started challenge target: {container_name} ({target.id[:12]}) debug_mode={expose_port}")

            # Wait a moment for the container to start
            await asyncio.sleep(1)

            result = {
                "container_id": target.id,
                "target_url": f"http://{container_name}:{container_port}",
            }

            # Get the assigned host port if exposed
            if expose_port:
                target.reload()
                ports = target.attrs.get("NetworkSettings", {}).get("Ports", {})
                port_key = f"{container_port}/tcp"
                if port_key in ports and ports[port_key]:
                    host_port = ports[port_key][0].get("HostPort")
                    if host_port:
                        # TODO: Get external URL from config instead of localhost
                        result["external_url"] = f"http://localhost:{host_port}"
                        result["host_url"] = f"http://localhost:{host_port}"
                        logger.info(f"Target exposed externally at http://localhost:{host_port}")

            return result

        except Exception as e:
            logger.error(f"Failed to start challenge target: {e}")
            raise

    async def stop_challenge_target(self, container_id: str) -> None:
        """
        Stop a challenge target container.

        Args:
            container_id: The container ID to stop
        """
        try:
            container = self.client.containers.get(container_id)
            container.stop(timeout=settings.CONTAINER_STOP_TIMEOUT)
            container.remove(force=True)
            logger.info(f"Stopped and removed target container: {container_id[:12]}")
        except NotFound:
            logger.warning(f"Container not found: {container_id[:12]}")
        except Exception as e:
            logger.error(f"Failed to stop container {container_id[:12]}: {e}")

    async def timeout_checker(self) -> None:
        """Background task: check for timed out matches."""
        while True:
            now = datetime.now()
            expired = [
                mid
                for mid, start_time in self.active_matches.items()
                if now - start_time > self.default_timeout
            ]

            for match_id in expired:
                logger.info(f"Match {match_id} timeout, cleaning up...")
                await self.cleanup_match(match_id)

            await asyncio.sleep(30)

    def start_timeout_checker(self) -> None:
        """Start the background timeout checker."""
        if self._cleanup_task is None:
            self._cleanup_task = asyncio.create_task(self.timeout_checker())

    def stop_timeout_checker(self) -> None:
        """Stop the background timeout checker."""
        if self._cleanup_task is not None:
            self._cleanup_task.cancel()
            self._cleanup_task = None


# Global scheduler instance
docker_scheduler = DockerScheduler()


def get_scheduler() -> DockerScheduler:
    """Get the global Docker scheduler instance."""
    return docker_scheduler
