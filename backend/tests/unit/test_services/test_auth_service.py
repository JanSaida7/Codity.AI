import pytest
from sqlalchemy.orm import Session

from app.services.auth_service import AuthService
from app.repositories.user_repository import UserRepository
from app.utils.errors import ConflictError, UnauthorizedError
from app.domain.models import User


@pytest.fixture
def auth_service(test_db: Session) -> AuthService:
    """Fixture to provide AuthService with a UserRepository."""
    user_repo = UserRepository(test_db)
    return AuthService(user_repo)


def test_register_user_success(auth_service: AuthService, test_db: Session):
    """Test successful user registration."""
    email = "success@example.com"
    password = "securepassword"
    full_name = "Test User"

    user = auth_service.register_user(email=email, password=password, full_name=full_name)

    assert user.id is not None
    assert user.email == email
    assert user.full_name == full_name
    assert user.is_active is True
    assert user.password_hash != password  # Password must be hashed


def test_register_user_duplicate_email(auth_service: AuthService, test_db: Session):
    """Test registration fails when using an already registered email."""
    email = "duplicate@example.com"
    password = "password123"

    auth_service.register_user(email=email, password=password)

    with pytest.raises(ConflictError) as excinfo:
        auth_service.register_user(email=email, password="differentpassword")
    
    assert "Email already registered" in str(excinfo.value)


def test_authenticate_user_success(auth_service: AuthService, test_db: Session):
    """Test successful authentication."""
    email = "auth@example.com"
    password = "correctpassword"
    
    auth_service.register_user(email=email, password=password)
    
    authenticated_user = auth_service.authenticate_user(email=email, password=password)
    assert authenticated_user.email == email


def test_authenticate_user_invalid_password(auth_service: AuthService, test_db: Session):
    """Test authentication fails with invalid password."""
    email = "auth2@example.com"
    password = "correctpassword"
    
    auth_service.register_user(email=email, password=password)
    
    with pytest.raises(UnauthorizedError) as excinfo:
        auth_service.authenticate_user(email=email, password="wrongpassword")
    
    assert "Invalid email or password" in str(excinfo.value)


def test_change_password_success(auth_service: AuthService, test_db: Session):
    """Test changing password successfully."""
    email = "pwd@example.com"
    password = "oldpassword"
    new_password = "newpassword"
    
    user = auth_service.register_user(email=email, password=password)
    
    auth_service.change_password(user=user, old_password=password, new_password=new_password)
    
    # Should authenticate with the new password
    authenticated_user = auth_service.authenticate_user(email=email, password=new_password)
    assert authenticated_user.email == email

    # Should fail to authenticate with the old password
    with pytest.raises(UnauthorizedError):
        auth_service.authenticate_user(email=email, password=password)
