from typing import Optional, List
from uuid import UUID

from app.domain.models import Project
from app.repositories.project_repository import ProjectRepository
from app.services.organization_service import OrganizationService
from app.utils.errors import ConflictError, NotFoundError


class ProjectService:
    """
    Service handling Project CRUD and scopes within organizations.
    """

    def __init__(self, project_repository: ProjectRepository, org_service: OrganizationService):
        """
        Initialize the ProjectService.
        
        Args:
            project_repository: The project repository.
            org_service: The organization service.
        """
        self.project_repo = project_repository
        self.org_service = org_service

    def create_project(self, name: str, slug: str, org_id: UUID, user_id: UUID) -> Project:
        """
        Create a project under an organization. Requires Admin/Owner roles.
        
        Args:
            name: Project display name.
            slug: Project URL slug (must be unique inside organization).
            org_id: Parent organization UUID.
            user_id: Creator user UUID.
            
        Returns:
            Project: The created project.
            
        Raises:
            ConflictError: If the slug already exists in the organization.
        """
        # Verify user is admin or owner of the organization
        self.org_service.verify_admin_or_owner_membership(org_id, user_id)

        # Check slug uniqueness within this organization
        existing = self.project_repo.get_by_slug(org_id, slug)
        if existing:
            raise ConflictError("Project slug already exists in this organization")

        project = Project(
            organization_id=org_id,
            name=name,
            slug=slug,
            created_by_user_id=user_id
        )
        return self.project_repo.create(project)

    def get_project(self, project_id: UUID, user_id: UUID) -> Project:
        """
        Retrieve a project by ID. Requires membership in the parent organization.
        
        Args:
            project_id: Project UUID.
            user_id: Requesting user UUID.
            
        Returns:
            Project: The project.
        """
        project = self.project_repo.get_by_id(project_id)
        if not project:
            raise NotFoundError("Project not found")

        # Verify requesting user belongs to the parent organization
        self.org_service.verify_membership(project.organization_id, user_id)
        return project

    def get_project_by_slug(self, org_id: UUID, slug: str, user_id: UUID) -> Project:
        """
        Retrieve a project by its slug in an organization. Requires membership.
        
        Args:
            org_id: Organization UUID.
            slug: Project slug.
            user_id: Requesting user UUID.
            
        Returns:
            Project: The project.
        """
        self.org_service.verify_membership(org_id, user_id)
        project = self.project_repo.get_by_slug(org_id, slug)
        if not project:
            raise NotFoundError("Project not found")
        return project

    def list_projects(self, org_id: UUID, user_id: UUID) -> List[Project]:
        """
        List all projects in an organization. Requires membership.
        
        Args:
            org_id: Organization UUID.
            user_id: Requesting user UUID.
            
        Returns:
            List[Project]: Projects.
        """
        self.org_service.verify_membership(org_id, user_id)
        return self.project_repo.get_by_org_id(org_id)

    def update_project(
        self,
        project_id: UUID,
        user_id: UUID,
        name: Optional[str] = None,
        slug: Optional[str] = None
    ) -> Project:
        """
        Update project details. Requires Admin/Owner roles.
        
        Args:
            project_id: Project UUID.
            user_id: Requesting user UUID.
            name: Optional new name.
            slug: Optional new slug.
            
        Returns:
            Project: Updated project.
        """
        project = self.project_repo.get_by_id(project_id)
        if not project:
            raise NotFoundError("Project not found")

        # Require admin/owner in the parent organization
        self.org_service.verify_admin_or_owner_membership(project.organization_id, user_id)

        if slug and slug != project.slug:
            existing = self.project_repo.get_by_slug(project.organization_id, slug)
            if existing:
                raise ConflictError("Project slug already exists in this organization")
            project.slug = slug

        if name:
            project.name = name

        self.project_repo.update()
        return project

    def delete_project(self, project_id: UUID, user_id: UUID) -> None:
        """
        Delete a project. Requires Admin/Owner roles.
        
        Args:
            project_id: Project UUID.
            user_id: Requesting user UUID.
        """
        project = self.project_repo.get_by_id(project_id)
        if not project:
            raise NotFoundError("Project not found")

        # Require admin/owner in the parent organization
        self.org_service.verify_admin_or_owner_membership(project.organization_id, user_id)

        self.project_repo.delete(project)
