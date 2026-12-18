"""Organization, Member, and API Key schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class OrganizationCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=255)
    organization_type: str = Field(default="educational_institution", max_length=64)
    registration_number: str | None = Field(default=None, max_length=128)
    country: str = Field(default="US", max_length=64)
    website_url: str | None = Field(default=None, max_length=512)
    contact_email: EmailStr
    description: str | None = None
    issuer_wallet_address: str | None = Field(default=None, max_length=64)


class OrganizationUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=255)
    website_url: str | None = None
    contact_email: EmailStr | None = None
    description: str | None = None
    issuer_wallet_address: str | None = Field(default=None, max_length=64)


class OrganizationApprovalRequest(BaseModel):
    approved: bool
    notes: str | None = None
    authorize_on_chain: bool = False


class OrganizationSuspendRequest(BaseModel):
    suspended: bool
    reason: str = Field(min_length=3, max_length=500)


class OrganizationMemberInviteRequest(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=200)
    role_name: str = Field(default="org_staff", pattern="^(org_admin|org_staff)$")
    can_issue_documents: bool = True
    can_revoke_documents: bool = False


class ApiKeyCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=128)
    scopes: str = "documents:read,documents:issue,verify:read"


class OrganizationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    slug: str
    organization_type: str
    registration_number: str | None
    country: str
    website_url: str | None
    contact_email: str
    description: str | None
    verification_status: str
    verification_notes: str | None
    issuer_wallet_address: str | None
    blockchain_authorized: bool
    is_suspended: bool
    created_at: datetime


class OrganizationMemberResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    user_id: UUID
    role_name: str
    can_issue_documents: bool
    can_revoke_documents: bool
    is_active: bool
    created_at: datetime


class ApiKeyResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    name: str
    key_prefix: str
    scopes: str
    is_active: bool
    created_at: datetime
    plaintext_key: str | None = None
