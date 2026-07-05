from typing import Optional, List, Tuple
from uuid import UUID
from sqlalchemy.orm import Session

from app.domain.models import Organization, OrganizationMember, User
from app.repositories.base import BaseRepository


class OrganizationRepository(BaseRepository[Organization]):
    """
    Repository for database operations related to Organization and OrganizationMember models.
    """

    def __init__(self, db: Session):
        """
        Initialize the Organization repository.
        
        Args:
            db: The database session.
        """
        super().__init__(model=Organization, db=db)

    def get_by_slug(self, slug: str) -> Optional[Organization]:
        """
        Retrieve an organization by its slug.
        
        Args:
            slug: The organization's slug.
            
        Returns:
            Optional[Organization]: The organization if found, None otherwise.
        """
        return self.db.query(self.model).filter(self.model.slug == slug).first()

    def get_member(self, org_id: UUID, user_id: UUID) -> Optional[OrganizationMember]:
        """
        Retrieve a specific user's membership details in an organization.
        
        Args:
            org_id: The organization UUID.
            user_id: The user UUID.
            
        Returns:
            Optional[OrganizationMember]: Membership info if found, None otherwise.
        """
        return (
            self.db.query(OrganizationMember)
            .filter(
                OrganizationMember.organization_id == org_id,
                OrganizationMember.user_id == user_id
            )
            .first()
        )

    def add_member(self, org_id: UUID, user_id: UUID, role: str) -> OrganizationMember:
        """
        Add a user as a member to an organization.
        
        Args:
            org_id: The organization UUID.
            user_id: The user UUID.
            role: The role name (e.g. admin, member).
            
        Returns:
            OrganizationMember: The newly created membership mapping object.
        """
        member = OrganizationMember(
            organization_id=org_id,
            user_id=user_id,
            role=role
        )
        self.db.add(member)
        self.db.commit()
        self.db.refresh(member)
        return member

    def remove_member(self, org_id: UUID, user_id: UUID) -> None:
        """
        Remove a user from an organization.
        
        Args:
            org_id: The organization UUID.
            user_id: The user UUID.
        """
        member = self.get_member(org_id, user_id)
        if member:
            self.db.delete(member)
            self.db.commit()

    def get_members(self, org_id: UUID) -> List[Tuple[OrganizationMember, User]]:
        """
        List all members of an organization, joining with their User profile details.
        
        Args:
            org_id: The organization UUID.
            
        Returns:
            List[Tuple[OrganizationMember, User]]: List of membership and user tuples.
        """
        return (
            self.db.query(OrganizationMember, User)
            .join(User, OrganizationMember.user_id == User.id)
            .filter(OrganizationMember.organization_id == org_id)
            .all()
        )

    def get_user_organizations(self, user_id: UUID) -> List[Organization]:
        """
        List all organizations a user belongs to.
        
        Args:
            user_id: The user UUID.
            
        Returns:
            List[Organization]: List of organizations.
        """
        return (
            self.db.query(self.model)
            .join(OrganizationMember, self.model.id == OrganizationMember.organization_id)
            .filter(OrganizationMember.user_id == user_id)
            .all()
        )
