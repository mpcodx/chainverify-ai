"""Document, Version, Category, Template, Commitment, and Revocation models."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, UUIDTimestampMixin


class DocumentCategory(UUIDTimestampMixin, Base):
    __tablename__ = "document_categories"

    organization_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=True
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    slug: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    description: Mapped[str] = mapped_column(String(500), default="", nullable=False)


class DocumentTemplate(UUIDTimestampMixin, Base):
    __tablename__ = "document_templates"
    __table_args__ = (Index("ix_doc_templates_org_id", "organization_id"),)

    organization_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False
    )
    category_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("document_categories.id", ondelete="SET NULL"), nullable=True
    )
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    layout_config: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    qr_placement: Mapped[dict] = mapped_column(
        JSON, default=lambda: {"x": 40, "y": 40, "size": 120}, nullable=False
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class Document(UUIDTimestampMixin, Base):
    __tablename__ = "documents"
    __table_args__ = (
        Index("ix_documents_org_id", "organization_id"),
        Index("ix_documents_owner_user_id", "owner_user_id"),
        Index("ix_documents_public_id", "public_document_id"),
        Index("ix_documents_status", "status"),
    )

    public_document_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    organization_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False
    )
    uploaded_by_user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    owner_user_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    owner_email: Mapped[str | None] = mapped_column(String(320), nullable=True)
    owner_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    category_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("document_categories.id", ondelete="SET NULL"), nullable=True
    )
    template_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("document_templates.id", ondelete="SET NULL"), nullable=True
    )

    title: Mapped[str] = mapped_column(String(255), nullable=False)
    document_type: Mapped[str] = mapped_column(String(100), default="certificate", nullable=False)
    certificate_number: Mapped[str | None] = mapped_column(String(128), nullable=True)
    metadata_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)

    status: Mapped[str] = mapped_column(
        String(32), default="uploaded", nullable=False
    )  # uploaded, pending_chain, issued, revoked, failed
    current_version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    allow_public_download: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    allow_owner_download: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    sharing_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    qr_access_revoked: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    issued_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class DocumentVersion(UUIDTimestampMixin, Base):
    __tablename__ = "document_versions"
    __table_args__ = (
        UniqueConstraint("document_id", "version_number"),
        Index("ix_doc_versions_sha256", "sha256_digest"),
    )

    document_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    sanitized_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    storage_key: Mapped[str] = mapped_column(String(512), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(128), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    sha256_digest: Mapped[str] = mapped_column(String(64), nullable=False)
    malware_scan_status: Mapped[str] = mapped_column(String(32), default="skipped", nullable=False)
    uploaded_by_user_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )


class DocumentCommitment(UUIDTimestampMixin, Base):
    __tablename__ = "document_commitments"
    __table_args__ = (
        Index("ix_doc_commitments_doc_id", "document_id"),
        Index("ix_doc_commitments_hash", "commitment_hex"),
    )

    document_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False
    )
    version_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("document_versions.id", ondelete="CASCADE"), nullable=False
    )
    hash_algorithm: Mapped[str] = mapped_column(String(32), default="SHA256-SALTED-V1", nullable=False)
    document_digest_hex: Mapped[str] = mapped_column(String(64), nullable=False)
    salt_encrypted: Mapped[str] = mapped_column(Text, nullable=False)
    commitment_hex: Mapped[str] = mapped_column(String(66), nullable=False)
    document_key_hex: Mapped[str] = mapped_column(String(66), nullable=False)


class DocumentRevocation(UUIDTimestampMixin, Base):
    __tablename__ = "document_revocations"
    __table_args__ = (Index("ix_doc_revocations_doc_id", "document_id"),)

    document_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    revoked_by_user_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    reason_hash_hex: Mapped[str] = mapped_column(String(66), nullable=False)
    revoked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    blockchain_tx_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("blockchain_transactions.id", ondelete="SET NULL"), nullable=True
    )
