from typing import Any
from fastapi import APIRouter, Depends, status

from app.domain.models import User
from app.dependencies import get_auth_service, get_current_user
from app.api.schemas.auth import (
    RegisterRequest,
    LoginRequest,
    TokenResponse,
    UserResponse,
    ChangePasswordRequest,
)
from app.services.auth_service import AuthService

router = APIRouter()


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(
    req: RegisterRequest,
    auth_service: AuthService = Depends(get_auth_service)
) -> Any:
    """
    Register a new user account.
    """
    user = auth_service.register_user(
        email=req.email,
        password=req.password,
        full_name=req.full_name
    )
    return user


@router.post("/login", response_model=TokenResponse)
def login(
    req: LoginRequest,
    auth_service: AuthService = Depends(get_auth_service)
) -> Any:
    """
    Authenticate user and return a JWT access token.
    """
    user = auth_service.authenticate_user(email=req.email, password=req.password)
    token = auth_service.create_user_token(user)
    return TokenResponse(access_token=token, token_type="bearer")


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)) -> Any:
    """
    Get current authenticated user profile.
    """
    return current_user


@router.post("/change-password", status_code=status.HTTP_200_OK)
def change_password(
    req: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    auth_service: AuthService = Depends(get_auth_service),
) -> Any:
    """
    Change password for the current authenticated user.
    """
    auth_service.change_password(
        user=current_user,
        old_password=req.old_password,
        new_password=req.new_password
    )
    return {"message": "Password changed successfully"}
