from typing import Any, List
from uuid import UUID
from fastapi import APIRouter, Depends, status

from app.domain.models import User
from app.dependencies import get_current_user, get_project_service
from app.api.schemas.projects import (
    ProjectCreate,
    ProjectUpdate,
    ProjectResponse,
)
from app.services.project_service import ProjectService

router = APIRouter()


@router.post("/organizations/{org_id}/projects", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
def create_project(
    org_id: UUID,
    req: ProjectCreate,
    current_user: User = Depends(get_current_user),
    project_service: ProjectService = Depends(get_project_service)
) -> Any:
    """
    Create a new project under a specific organization. Requires Admin or Owner roles.
    """
    return project_service.create_project(
        name=req.name,
        slug=req.slug,
        org_id=org_id,
        user_id=current_user.id
    )


@router.get("/organizations/{org_id}/projects", response_model=List[ProjectResponse])
def list_projects(
    org_id: UUID,
    current_user: User = Depends(get_current_user),
    project_service: ProjectService = Depends(get_project_service)
) -> Any:
    """
    List all projects belonging to a specific organization. Requires membership.
    """
    return project_service.list_projects(org_id, current_user.id)


@router.get("/{project_id}", response_model=ProjectResponse)
def get_project(
    project_id: UUID,
    current_user: User = Depends(get_current_user),
    project_service: ProjectService = Depends(get_project_service)
) -> Any:
    """
    Retrieve project details by ID. Requires membership in the parent organization.
    """
    return project_service.get_project(project_id, current_user.id)


@router.patch("/{project_id}", response_model=ProjectResponse)
def update_project(
    project_id: UUID,
    req: ProjectUpdate,
    current_user: User = Depends(get_current_user),
    project_service: ProjectService = Depends(get_project_service)
) -> Any:
    """
    Update project details. Requires Admin or Owner roles in parent organization.
    """
    return project_service.update_project(
        project_id=project_id,
        user_id=current_user.id,
        name=req.name,
        slug=req.slug
    )


@router.delete("/{project_id}", status_code=status.HTTP_200_OK)
def delete_project(
    project_id: UUID,
    current_user: User = Depends(get_current_user),
    project_service: ProjectService = Depends(get_project_service)
) -> Any:
    """
    Delete a project. Requires Admin or Owner roles in parent organization.
    """
    project_service.delete_project(project_id, current_user.id)
    return {"message": "Project deleted successfully"}
