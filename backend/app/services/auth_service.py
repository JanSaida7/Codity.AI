from typing import Optional
from sqlalchemy.orm import Session

from app.domain.models import User
from app.repositories.user_repository import UserRepository
from app.utils.security import hash_password, verify_password, create_access_token
from app.utils.errors import ConflictError, UnauthorizedError


class AuthService:
    """
    Service handling user authentication, registration, and credential updates.
    """

    def __init__(self, user_repository: UserRepository):
        """
        Initialize the AuthService.
        
        Args:
            user_repository: The user repository instance.
        """
        self.user_repo = user_repository

    def register_user(self, email: str, password: str, full_name: Optional[str] = None) -> User:
        """
        Register a new user in the system.
        
        Args:
            email: The user's email address.
            password: The user's plain text password.
            full_name: The user's full name.
            
        Returns:
            User: The newly created User database object.
            
        Raises:
            ConflictError: If the email is already registered.
        """
        existing_user = self.user_repo.get_by_email(email)
        if existing_user:
            raise ConflictError("Email already registered")

        hashed = hash_password(password)
        new_user = User(
            email=email,
            password_hash=hashed,
            full_name=full_name,
            is_active=True
        )
        return self.user_repo.create(new_user)

    def authenticate_user(self, email: str, password: str) -> User:
        """
        Authenticate a user with email and password.
        
        Args:
            email: The user's email.
            password: The user's plain text password.
            
        Returns:
            User: The authenticated User model instance.
            
        Raises:
            UnauthorizedError: If email doesn't exist or password doesn't match.
        """
        user = self.user_repo.get_by_email(email)
        if not user:
            raise UnauthorizedError("Invalid email or password")

        if not verify_password(password, user.password_hash):
            raise UnauthorizedError("Invalid email or password")

        if not user.is_active:
            raise UnauthorizedError("User account is inactive")

        return user

    def create_user_token(self, user: User) -> str:
        """
        Generate a JWT access token for a user.
        
        Args:
            user: The User instance.
            
        Returns:
            str: Generated JWT access token.
        """
        return create_access_token({"sub": str(user.id), "email": user.email})

    def change_password(self, user: User, old_password: str, new_password: str) -> None:
        """
        Change the password for a user.
        
        Args:
            user: The current User instance.
            old_password: The user's current plain text password.
            new_password: The user's new plain text password.
            
        Raises:
            UnauthorizedError: If the current password verification fails.
        """
        if not verify_password(old_password, user.password_hash):
            raise UnauthorizedError("Invalid current password")

        user.password_hash = hash_password(new_password)
        self.user_repo.update()
