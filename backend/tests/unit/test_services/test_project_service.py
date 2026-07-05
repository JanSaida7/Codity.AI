import pytest
from sqlalchemy.orm import Session

from app.services.organization_service import OrganizationService
from app.services.project_service import ProjectService
from app.repositories.organization_repository import OrganizationRepository
from app.repositories.project_repository import ProjectRepository
from app.repositories.user_repository import UserRepository
from app.utils.errors import ConflictError, ForbiddenError, NotFoundError
from app.domain.models import User


@pytest.fixture
def services(test_db: Session) -> dict:
    """Fixture to provide Org and Project services."""
    org_repo = OrganizationRepository(test_db)
    user_repo = UserRepository(test_db)
    project_repo = ProjectRepository(test_db)
    
    org_service = OrganizationService(org_repo, user_repo)
    project_service = ProjectService(project_repo, org_service)
    return {"org": org_service, "project": project_service}


@pytest.fixture
def test_users(test_db: Session) -> dict:
    """Create test users."""
    from app.domain.models import Organization, OrganizationMember, Project
    test_db.query(OrganizationMember).delete()
    test_db.query(Project).delete()
    test_db.query(Organization).delete()
    test_db.query(User).delete()
    test_db.commit()
    user_repo = UserRepository(test_db)
    u1 = User(email="owner@example.com", password_hash="dummy", full_name="Owner User")
    u2 = User(email="member@example.com", password_hash="dummy", full_name="Member User")
    u3 = User(email="stranger@example.com", password_hash="dummy", full_name="Stranger User")
    
    user_repo.create(u1)
    user_repo.create(u2)
    user_repo.create(u3)
    return {"owner": u1, "member": u2, "stranger": u3}


def test_create_project_success(services: dict, test_db: Session, test_users: dict):
    """Test successful project creation by an organization admin/owner."""
    org_service = services["org"]
    project_service = services["project"]
    owner = test_users["owner"]
    
    org = org_service.create_organization(name="Project Org", slug="project-org", owner_user_id=owner.id)
    
    proj = project_service.create_project(name="Project One", slug="proj-1", org_id=org.id, user_id=owner.id)
    
    assert proj.id is not None
    assert proj.name == "Project One"
    assert proj.slug == "proj-1"
    assert proj.organization_id == org.id
    assert proj.created_by_user_id == owner.id


def test_create_project_slug_isolation(services: dict, test_db: Session, test_users: dict):
    """Test project slug uniqueness constraints within and across organizations."""
    org_service = services["org"]
    project_service = services["project"]
    owner = test_users["owner"]
    
    org1 = org_service.create_organization(name="Org One", slug="org-1", owner_user_id=owner.id)
    org2 = org_service.create_organization(name="Org Two", slug="org-2", owner_user_id=owner.id)
    
    # Create project 1 in Org 1
    project_service.create_project(name="Proj", slug="shared", org_id=org1.id, user_id=owner.id)
    
    # Creating same slug in Org 1 should fail
    with pytest.raises(ConflictError):
        project_service.create_project(name="Proj Duplicate", slug="shared", org_id=org1.id, user_id=owner.id)
        
    # Creating same slug in Org 2 should succeed (slug uniqueness is organization-scoped)
    proj2 = project_service.create_project(name="Proj", slug="shared", org_id=org2.id, user_id=owner.id)
    assert proj2.id is not None


def test_project_rbac_and_membership(services: dict, test_db: Session, test_users: dict):
    """Test access rights for creating and reading projects."""
    org_service = services["org"]
    project_service = services["project"]
    owner = test_users["owner"]
    member = test_users["member"]
    stranger = test_users["stranger"]
    
    org = org_service.create_organization(name="Access Org", slug="access-org", owner_user_id=owner.id)
    
    # Add regular member
    org_service.add_organization_member(org.id, owner.id, member.email, role="member")
    
    # Regular member (non-admin) cannot create a project
    with pytest.raises(ForbiddenError):
        project_service.create_project(name="Proj", slug="proj", org_id=org.id, user_id=member.id)
        
    # Owner creates a project
    proj = project_service.create_project(name="Proj", slug="proj", org_id=org.id, user_id=owner.id)
    
    # Regular member can read the project
    fetched = project_service.get_project(proj.id, member.id)
    assert fetched.id == proj.id
    
    # Stranger (non-member) cannot read the project
    with pytest.raises(ForbiddenError):
        project_service.get_project(proj.id, stranger.id)
