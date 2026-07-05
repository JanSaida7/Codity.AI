from typing import Any, List
from uuid import UUID
from fastapi import APIRouter, Depends, status

from app.domain.models import User
from app.dependencies import get_current_user, get_organization_service
from app.api.schemas.organizations import (
    OrganizationCreate,
    OrganizationUpdate,
    OrganizationResponse,
    MemberAdd,
    MemberUpdate,
    MemberResponse,
)
from app.services.organization_service import OrganizationService

router = APIRouter()


@router.post("", response_model=OrganizationResponse, status_code=status.HTTP_201_CREATED)
def create_organization(
    req: OrganizationCreate,
    current_user: User = Depends(get_current_user),
    org_service: OrganizationService = Depends(get_organization_service)
) -> Any:
    """
    Create a new organization. The creator is assigned as owner.
    """
    return org_service.create_organization(
        name=req.name,
        slug=req.slug,
        owner_user_id=current_user.id
    )


@router.get("", response_model=List[OrganizationResponse])
def list_organizations(
    current_user: User = Depends(get_current_user),
    org_service: OrganizationService = Depends(get_organization_service)
) -> Any:
    """
    List all organizations the current authenticated user belongs to.
    """
    return org_service.get_user_organizations(current_user.id)


@router.get("/{org_id}", response_model=OrganizationResponse)
def get_organization(
    org_id: UUID,
    current_user: User = Depends(get_current_user),
    org_service: OrganizationService = Depends(get_organization_service)
) -> Any:
    """
    Retrieve details of an organization (requires membership).
    """
    return org_service.get_organization(org_id, current_user.id)


@router.patch("/{org_id}", response_model=OrganizationResponse)
def update_organization(
    org_id: UUID,
    req: OrganizationUpdate,
    current_user: User = Depends(get_current_user),
    org_service: OrganizationService = Depends(get_organization_service)
) -> Any:
    """
    Update organization details. Requires Admin or Owner roles.
    """
    return org_service.update_organization(
        org_id=org_id,
        user_id=current_user.id,
        name=req.name,
        slug=req.slug
    )


@router.delete("/{org_id}", status_code=status.HTTP_200_OK)
def delete_organization(
    org_id: UUID,
    current_user: User = Depends(get_current_user),
    org_service: OrganizationService = Depends(get_organization_service)
) -> Any:
    """
    Delete an organization. Requires Owner role.
    """
    org_service.delete_organization(org_id, current_user.id)
    return {"message": "Organization deleted successfully"}


@router.post("/{org_id}/members", response_model=MemberResponse, status_code=status.HTTP_201_CREATED)
def add_member(
    org_id: UUID,
    req: MemberAdd,
    current_user: User = Depends(get_current_user),
    org_service: OrganizationService = Depends(get_organization_service)
) -> Any:
    """
    Add a user by email to the organization. Requires Admin or Owner roles.
    """
    member = org_service.add_organization_member(
        org_id=org_id,
        current_user_id=current_user.id,
        email=req.email,
        role=req.role
    )
    return MemberResponse(
        user_id=member.user_id,
        email=member.user.email,
        full_name=member.user.full_name,
        role=member.role
    )


@router.get("/{org_id}/members", response_model=List[MemberResponse])
def list_members(
    org_id: UUID,
    current_user: User = Depends(get_current_user),
    org_service: OrganizationService = Depends(get_organization_service)
) -> Any:
    """
    List all members in the organization. Requires membership.
    """
    members = org_service.list_organization_members(org_id, current_user.id)
    return [
        MemberResponse(
            user_id=m.user_id,
            email=u.email,
            full_name=u.full_name,
            role=m.role
        )
        for m, u in members
    ]


@router.patch("/{org_id}/members/{target_user_id}", response_model=MemberResponse)
def update_member_role(
    org_id: UUID,
    target_user_id: UUID,
    req: MemberUpdate,
    current_user: User = Depends(get_current_user),
    org_service: OrganizationService = Depends(get_organization_service)
) -> Any:
    """
    Update a member's role. Requires Admin or Owner roles.
    """
    member = org_service.update_organization_member(
        org_id=org_id,
        current_user_id=current_user.id,
        target_user_id=target_user_id,
        role=req.role
    )
    return MemberResponse(
        user_id=member.user_id,
        email=member.user.email,
        full_name=member.user.full_name,
        role=member.role
    )


@router.delete("/{org_id}/members/{target_user_id}", status_code=status.HTTP_200_OK)
def remove_member(
    org_id: UUID,
    target_user_id: UUID,
    current_user: User = Depends(get_current_user),
    org_service: OrganizationService = Depends(get_organization_service)
) -> Any:
    """
    Remove a member from the organization. Requires Admin/Owner roles or leaving themselves.
    """
    org_service.remove_organization_member(
        org_id=org_id,
        current_user_id=current_user.id,
        target_user_id=target_user_id
    )
    return {"message": "Member removed successfully"}
