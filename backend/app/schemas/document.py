"""Document, Issuance, Template, Revocation, and Verification schemas."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class DocumentIssueRequest(BaseModel):
    document_id: UUID
    owner_email: EmailStr | None = None
    owner_name: str | None = Field(default=None, max_length=200)
    certificate_number: str | None = Field(default=None, max_length=128)
    metadata: dict[str, Any] = Field(default_factory=dict)


class DocumentRevokeRequest(BaseModel):
    reason: str = Field(min_length=5, max_length=1000)


class DocumentSharingUpdateRequest(BaseModel):
    sharing_enabled: bool
    allow_public_download: bool = False
    allow_owner_download: bool = True


class DocumentTemplateCreateRequest(BaseModel):
    organization_id: UUID
    name: str = Field(min_length=2, max_length=150)
    description: str | None = None
    layout_config: dict[str, Any] = Field(default_factory=dict)
    qr_placement: dict[str, Any] = Field(default_factory=lambda: {"x": 40, "y": 40, "size": 120})


class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    public_document_id: str
    organization_id: UUID
    owner_user_id: UUID | None
    owner_email: str | None
    owner_name: str | None
    title: str
    document_type: str
    certificate_number: str | None
    status: str
    current_version: int
    allow_public_download: bool
    allow_owner_download: bool
    sharing_enabled: bool
    qr_access_revoked: bool
    metadata_json: dict[str, Any]
    issued_at: datetime | None
    created_at: datetime
    sha256_digest: str | None = None
    commitment_hex: str | None = None
    tx_hash: str | None = None
    tx_status: str | None = None
    verification_url: str | None = None


class VerifyRequest(BaseModel):
    document_id: str = Field(min_length=4, max_length=64)
    file_sha256: str | None = Field(default=None, min_length=64, max_length=64)


class VerificationResponse(BaseModel):
    status: str  # VERIFIED, INVALID, MODIFIED, REVOKED, PENDING, NOT_FOUND, UNAVAILABLE
    public_document_id: str
    document_title: str | None = None
    document_type: str | None = None
    issuer_name: str | None = None
    issuer_verified: bool = False
    issuer_wallet: str | None = None
    issued_at: datetime | None = None
    revoked_at: datetime | None = None
    revocation_reason: str | None = None
    commitment_hex: str | None = None
    tx_hash: str | None = None
    block_number: int | None = None
    confirmations: int = 0
    blockchain_checked: bool = False
    file_hash_matched: bool | None = None
    message: str


class AIAnalyzeRequest(BaseModel):
    document_id: UUID
    external_ai_consent: bool = False


class AIAnalysisResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    document_id: UUID
    ocr_engine: str
    extracted_text: str
    extracted_entities: dict[str, Any]
    predicted_category: str
    category_confidence: float
    duplicate_detected: bool
    duplicate_matches: list[dict[str, Any]]
    tampering_risk_score: float
    tampering_flags: list[str]
    advisory_summary: str
    is_advisory_only: bool
    created_at: datetime
