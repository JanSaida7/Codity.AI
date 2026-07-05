from typing import Optional, List, Tuple
from uuid import UUID

from app.domain.models import Organization, OrganizationMember, User
from app.repositories.organization_repository import OrganizationRepository
from app.repositories.user_repository import UserRepository
from app.utils.errors import ConflictError, NotFoundError, ForbiddenError


class OrganizationService:
    """
    Service handling tenancy creation, membership updates, and RBAC validations.
    """

    def __init__(self, org_repository: OrganizationRepository, user_repository: UserRepository):
        """
        Initialize the OrganizationService.
        
        Args:
            org_repository: The organization repository.
            user_repository: The user repository.
        """
        self.org_repo = org_repository
        self.user_repo = user_repository

    def verify_membership(self, org_id: UUID, user_id: UUID) -> OrganizationMember:
        """
        Verify that a user is a member of an organization.
        
        Args:
            org_id: The organization UUID.
            user_id: The user UUID.
            
        Returns:
            OrganizationMember: The membership record.
            
        Raises:
            ForbiddenError: If the user is not a member.
        """
        member = self.org_repo.get_member(org_id, user_id)
        if not member:
            raise ForbiddenError("You are not a member of this organization")
        return member

    def verify_admin_or_owner_membership(self, org_id: UUID, user_id: UUID) -> OrganizationMember:
        """
        Verify that a user is an admin or owner of an organization.
        
        Args:
            org_id: The organization UUID.
            user_id: The user UUID.
            
        Returns:
            OrganizationMember: The membership record.
            
        Raises:
            ForbiddenError: If user lacks admin/owner privileges.
        """
        member = self.verify_membership(org_id, user_id)
        if member.role not in ("admin", "owner"):
            raise ForbiddenError("Admin or owner permissions required")
        return member

    def create_organization(self, name: str, slug: str, owner_user_id: UUID) -> Organization:
        """
        Create a new organization and assign the creator as the owner.
        
        Args:
            name: The organization display name.
            slug: Globally unique URL slug.
            owner_user_id: The owner user UUID.
            
        Returns:
            Organization: The created organization.
            
        Raises:
            ConflictError: If the slug is already registered.
        """
        existing = self.org_repo.get_by_slug(slug)
        if existing:
            raise ConflictError("Organization slug already exists")

        # Create organization
        org = Organization(
            name=name,
            slug=slug,
            owner_user_id=owner_user_id
        )
        created_org = self.org_repo.create(org)

        # Add owner membership
        self.org_repo.add_member(
            org_id=created_org.id,
            user_id=owner_user_id,
            role="owner"
        )
        return created_org

    def get_user_organizations(self, user_id: UUID) -> List[Organization]:
        """
        List all organizations a user belongs to.
        
        Args:
            user_id: The user UUID.
            
        Returns:
            List[Organization]: User's organizations.
        """
        return self.org_repo.get_user_organizations(user_id)

    def get_organization(self, org_id: UUID, user_id: UUID) -> Organization:
        """
        Retrieve details of an organization after verifying membership.
        
        Args:
            org_id: The organization UUID.
            user_id: The requesting user's UUID.
            
        Returns:
            Organization: The organization.
        """
        self.verify_membership(org_id, user_id)
        org = self.org_repo.get_by_id(org_id)
        if not org:
            raise NotFoundError("Organization not found")
        return org

    def update_organization(
        self,
        org_id: UUID,
        user_id: UUID,
        name: Optional[str] = None,
        slug: Optional[str] = None
    ) -> Organization:
        """
        Update organization details. Requires Admin or Owner roles.
        
        Args:
            org_id: The organization UUID.
            user_id: Requesting user UUID.
            name: Optional new name.
            slug: Optional new slug.
            
        Returns:
            Organization: The updated organization.
        """
        self.verify_admin_or_owner_membership(org_id, user_id)
        org = self.org_repo.get_by_id(org_id)
        if not org:
            raise NotFoundError("Organization not found")

        if slug and slug != org.slug:
            existing = self.org_repo.get_by_slug(slug)
            if existing:
                raise ConflictError("Organization slug already exists")
            org.slug = slug

        if name:
            org.name = name

        self.org_repo.update()
        return org

    def delete_organization(self, org_id: UUID, user_id: UUID) -> None:
        """
        Delete an organization. Requires Owner role.
        
        Args:
            org_id: The organization UUID.
            user_id: Requesting user UUID.
        """
        org = self.org_repo.get_by_id(org_id)
        if not org:
            raise NotFoundError("Organization not found")

        # Only the primary owner (defined by owner_user_id) or owner role can delete
        if org.owner_user_id != user_id:
            member = self.verify_membership(org_id, user_id)
            if member.role != "owner":
                raise ForbiddenError("Only organization owners can delete organizations")

        self.org_repo.delete(org)

    def add_organization_member(
        self,
        org_id: UUID,
        current_user_id: UUID,
        email: str,
        role: str = "member"
    ) -> OrganizationMember:
        """
        Add a user to the organization. Requires Admin/Owner roles.
        
        Args:
            org_id: Organization UUID.
            current_user_id: Active user performing action.
            email: Target user's email address.
            role: Assigned role (member, admin).
            
        Returns:
            OrganizationMember: The newly created membership mapping.
        """
        self.verify_admin_or_owner_membership(org_id, current_user_id)
        
        # Verify target user exists
        target_user = self.user_repo.get_by_email(email)
        if not target_user:
            raise NotFoundError(f"User with email '{email}' not found")

        # Check existing membership
        existing_member = self.org_repo.get_member(org_id, target_user.id)
        if existing_member:
            raise ConflictError("User is already a member of this organization")

        if role not in ("admin", "member", "owner"):
            raise ForbiddenError("Invalid role value")

        return self.org_repo.add_member(org_id, target_user.id, role)

    def list_organization_members(self, org_id: UUID, user_id: UUID) -> List[Tuple[OrganizationMember, User]]:
        """
        List all members of an organization. Requires membership.
        
        Args:
            org_id: The organization UUID.
            user_id: Requesting user UUID.
            
        Returns:
            List[Tuple[OrganizationMember, User]]: List of members and user records.
        """
        self.verify_membership(org_id, user_id)
        return self.org_repo.get_members(org_id)

    def update_organization_member(
        self,
        org_id: UUID,
        current_user_id: UUID,
        target_user_id: UUID,
        role: str
    ) -> OrganizationMember:
        """
        Update a member's role. Requires Admin/Owner privileges.
        
        Args:
            org_id: Organization UUID.
            current_user_id: Active user performing action.
            target_user_id: Member being updated.
            role: The new role.
            
        Returns:
            OrganizationMember: The updated membership.
        """
        self.verify_admin_or_owner_membership(org_id, current_user_id)
        org = self.org_repo.get_by_id(org_id)
        if not org:
            raise NotFoundError("Organization not found")

        target_member = self.org_repo.get_member(org_id, target_user_id)
        if not target_member:
            raise NotFoundError("Member not found in organization")

        # Prevent changing primary owner's role
        if org.owner_user_id == target_user_id:
            raise ForbiddenError("Cannot update the role of the primary organization owner")

        # Verify role value
        if role not in ("admin", "member", "owner"):
            raise ForbiddenError("Invalid role value")

        target_member.role = role
        self.org_repo.update()
        return target_member

    def remove_organization_member(self, org_id: UUID, current_user_id: UUID, target_user_id: UUID) -> None:
        """
        Remove a member from the organization. Requires Admin/Owner privileges (or user leaving).
        
        Args:
            org_id: Organization UUID.
            current_user_id: Active user performing action.
            target_user_id: Member being removed.
        """
        org = self.org_repo.get_by_id(org_id)
        if not org:
            raise NotFoundError("Organization not found")

        # Allow user to remove themselves (leave) or require admin/owner rights
        if current_user_id != target_user_id:
            self.verify_admin_or_owner_membership(org_id, current_user_id)

        target_member = self.org_repo.get_member(org_id, target_user_id)
        if not target_member:
            raise NotFoundError("Member not found in organization")

        # Prevent removing primary owner
        if org.owner_user_id == target_user_id:
            raise ForbiddenError("Cannot remove the primary organization owner")

        self.org_repo.remove_member(org_id, target_user_id)
