"""Docker Registry API client."""

import base64
import logging

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)


class RegistryClient:
    """Docker Registry API client."""

    def __init__(
        self,
        registry_url: str | None = None,
        username: str | None = None,
        password: str | None = None,
    ):
        self.registry_url = (registry_url or settings.REGISTRY_URL).rstrip("/")
        self.auth_header: dict[str, str] | None = None

        username = username or settings.REGISTRY_USERNAME
        password = password or settings.REGISTRY_PASSWORD

        if username and password:
            credentials = base64.b64encode(f"{username}:{password}".encode()).decode()
            self.auth_header = {"Authorization": f"Basic {credentials}"}

    def _get_headers(self) -> dict[str, str]:
        """Get headers for API requests."""
        return self.auth_header or {}

    async def list_repositories(self, team_project: str | None = None) -> list[str]:
        """List repositories."""
        async with httpx.AsyncClient() as client:
            try:
                resp = await client.get(
                    f"{self.registry_url}/v2/_catalog",
                    headers=self._get_headers(),
                    timeout=10.0,
                )
                resp.raise_for_status()
                repos = resp.json().get("repositories", [])

                if team_project:
                    repos = [r for r in repos if r.startswith(f"{team_project}/")]

                return repos
            except httpx.HTTPError as e:
                logger.error(f"Failed to list repositories: {e}")
                return []

    async def list_tags(self, repository: str) -> list[str]:
        """List image tags."""
        async with httpx.AsyncClient() as client:
            try:
                resp = await client.get(
                    f"{self.registry_url}/v2/{repository}/tags/list",
                    headers=self._get_headers(),
                    timeout=10.0,
                )
                resp.raise_for_status()
                return resp.json().get("tags", [])
            except httpx.HTTPError as e:
                logger.error(f"Failed to list tags for {repository}: {e}")
                return []

    async def get_manifest(self, repository: str, tag: str) -> dict:
        """Get image manifest."""
        async with httpx.AsyncClient() as client:
            headers = {
                **self._get_headers(),
                "Accept": "application/vnd.docker.distribution.manifest.v2+json",
            }
            try:
                resp = await client.get(
                    f"{self.registry_url}/v2/{repository}/manifests/{tag}",
                    headers=headers,
                    timeout=10.0,
                )
                resp.raise_for_status()
                return resp.json()
            except httpx.HTTPError as e:
                logger.error(f"Failed to get manifest for {repository}:{tag}: {e}")
                return {}

    async def delete_tag(self, repository: str, tag: str) -> bool:
        """Delete an image tag."""
        # First get the digest
        async with httpx.AsyncClient() as client:
            headers = {
                **self._get_headers(),
                "Accept": "application/vnd.docker.distribution.manifest.v2+json",
            }
            try:
                # Get manifest to find digest
                resp = await client.head(
                    f"{self.registry_url}/v2/{repository}/manifests/{tag}",
                    headers=headers,
                    timeout=10.0,
                )
                resp.raise_for_status()
                digest = resp.headers.get("Docker-Content-Digest")

                if not digest:
                    logger.error(f"Could not get digest for {repository}:{tag}")
                    return False

                # Delete by digest
                resp = await client.delete(
                    f"{self.registry_url}/v2/{repository}/manifests/{digest}",
                    headers=self._get_headers(),
                    timeout=10.0,
                )
                return resp.status_code == 202
            except httpx.HTTPError as e:
                logger.error(f"Failed to delete {repository}:{tag}: {e}")
                return False

    async def get_team_images(self, team_project: str) -> list[dict]:
        """Get all images for a team with their tags."""
        repos = await self.list_repositories(team_project)
        images = []

        for repo in repos:
            tags = await self.list_tags(repo)
            for tag in tags:
                images.append({"repository": repo, "tag": tag, "full_name": f"{repo}:{tag}"})

        return images


# Global client instance
registry_client = RegistryClient()


def get_registry_client() -> RegistryClient:
    """Get the global registry client instance."""
    return registry_client
