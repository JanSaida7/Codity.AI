import pytest
from sqlalchemy.orm import Session

from app.services.organization_service import OrganizationService
from app.repositories.organization_repository import OrganizationRepository
from app.repositories.user_repository import UserRepository
from app.utils.errors import ConflictError, ForbiddenError, NotFoundError
from app.domain.models import User


@pytest.fixture
def org_service(test_db: Session) -> OrganizationService:
    """Fixture to provide OrganizationService."""
    org_repo = OrganizationRepository(test_db)
    user_repo = UserRepository(test_db)
    return OrganizationService(org_repo, user_repo)


@pytest.fixture
def test_users(test_db: Session) -> dict:
    """Create test users."""
    from app.domain.models import Organization, OrganizationMember
    test_db.query(OrganizationMember).delete()
    test_db.query(Organization).delete()
    test_db.query(User).delete()
    test_db.commit()
    user_repo = UserRepository(test_db)
    u1 = User(email="owner_user@example.com", password_hash="dummy", full_name="Owner User")
    u2 = User(email="admin_user@example.com", password_hash="dummy", full_name="Admin User")
    u3 = User(email="regular_user@example.com", password_hash="dummy", full_name="Regular User")
    u4 = User(email="stranger_user@example.com", password_hash="dummy", full_name="Stranger User")
    
    user_repo.create(u1)
    user_repo.create(u2)
    user_repo.create(u3)
    user_repo.create(u4)
    return {"owner": u1, "admin": u2, "regular": u3, "stranger": u4}


def test_create_organization_success(org_service: OrganizationService, test_db: Session, test_users: dict):
    """Test successful organization creation, checking owner membership assignment."""
    owner = test_users["owner"]
    name = "Test Org"
    slug = "test-org"

    org = org_service.create_organization(name=name, slug=slug, owner_user_id=owner.id)

    assert org.id is not None
    assert org.name == name
    assert org.slug == slug
    assert org.owner_user_id == owner.id

    # Verify owner membership was added
    member = org_service.verify_membership(org.id, owner.id)
    assert member.role == "owner"


def test_create_organization_duplicate_slug(org_service: OrganizationService, test_db: Session, test_users: dict):
    """Test creating organization with duplicate slug fails."""
    owner = test_users["owner"]
    org_service.create_organization(name="Org One", slug="shared-slug", owner_user_id=owner.id)

    with pytest.raises(ConflictError):
        org_service.create_organization(name="Org Two", slug="shared-slug", owner_user_id=owner.id)


def test_get_organization_membership_required(org_service: OrganizationService, test_db: Session, test_users: dict):
    """Test reading organization info raises ForbiddenError for non-members."""
    owner = test_users["owner"]
    stranger = test_users["stranger"]
    org = org_service.create_organization(name="Private Org", slug="private-org", owner_user_id=owner.id)

    # Owner can get it
    fetched = org_service.get_organization(org.id, owner.id)
    assert fetched.id == org.id

    # Stranger cannot
    with pytest.raises(ForbiddenError):
        org_service.get_organization(org.id, stranger.id)


def test_add_member_success_and_rbac(org_service: OrganizationService, test_db: Session, test_users: dict):
    """Test member management flows and RBAC permissions."""
    owner = test_users["owner"]
    regular = test_users["regular"]
    stranger = test_users["stranger"]

    org = org_service.create_organization(name="RBAC Org", slug="rbac-org", owner_user_id=owner.id)

    # Owner adds a regular member
    member_record = org_service.add_organization_member(
        org_id=org.id,
        current_user_id=owner.id,
        email=regular.email,
        role="member"
    )
    assert member_record.user_id == regular.id
    assert member_record.role == "member"

    # Regular member (non-admin) tries to add a stranger -> should fail
    with pytest.raises(ForbiddenError):
        org_service.add_organization_member(
            org_id=org.id,
            current_user_id=regular.id,
            email=stranger.email,
            role="member"
        )
