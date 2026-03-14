"""Images API endpoints for managing team agent images."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from app.api.deps import get_current_team
from app.models.team import Team
from app.services.registry_client import get_registry_client

router = APIRouter(prefix="/images", tags=["images"])


class ImageInfo(BaseModel):
    """Image information."""

    repository: str
    tag: str
    full_name: str


class ImageListResponse(BaseModel):
    """Image list response."""

    images: list[str]
    details: list[ImageInfo]


class CredentialsResponse(BaseModel):
    """Registry credentials response."""

    registry_url: str
    username: str
    project: str
    push_command: str


@router.get("", response_model=ImageListResponse)
async def list_images(
    current_team: Annotated[Team, Depends(get_current_team)],
):
    """Get list of team's agent images."""
    registry = get_registry_client()
    team_project = current_team.harbor_project

    if not team_project:
        return ImageListResponse(images=[], details=[])

    images = await registry.get_team_images(team_project)

    return ImageListResponse(
        images=[img["full_name"] for img in images],
        details=[ImageInfo(**img) for img in images],
    )


@router.get("/{repository}/tags")
async def list_tags(
    repository: str,
    current_team: Annotated[Team, Depends(get_current_team)],
):
    """Get list of tags for a repository."""
    registry = get_registry_client()
    team_project = current_team.harbor_project

    # Validate repository belongs to team
    if team_project and not repository.startswith(f"{team_project}/"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Repository not owned by team",
        )

    tags = await registry.list_tags(repository)
    return {"repository": repository, "tags": tags}


@router.delete("/{repository}/{tag}")
async def delete_image(
    repository: str,
    tag: str,
    current_team: Annotated[Team, Depends(get_current_team)],
):
    """Delete an image tag."""
    registry = get_registry_client()
    team_project = current_team.harbor_project

    # Validate repository belongs to team
    if team_project and not repository.startswith(f"{team_project}/"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Repository not owned by team",
        )

    success = await registry.delete_tag(repository, tag)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete image",
        )

    return {"status": "deleted", "repository": repository, "tag": tag}


@router.get("/credentials", response_model=CredentialsResponse)
async def get_credentials(
    current_team: Annotated[Team, Depends(get_current_team)],
):
    """Get registry credentials for pushing images."""
    from app.core.config import settings

    team_project = current_team.harbor_project or current_team.name.lower().replace(" ", "-")

    # Parse registry host from URL
    registry_host = settings.REGISTRY_URL.replace("http://", "").replace("https://", "")

    return CredentialsResponse(
        registry_url=settings.REGISTRY_URL,
        username=team_project,
        project=team_project,
        push_command=f"docker push {registry_host}/{team_project}/your-agent:tag",
    )
