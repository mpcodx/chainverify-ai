"""Verification Logs, Tamper-Evident Audit Logs, Notifications, and AI Analysis models."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, UUIDTimestampMixin


class VerificationLog(UUIDTimestampMixin, Base):
    __tablename__ = "verification_logs"
    __table_args__ = (
        Index("ix_ver_logs_doc_id", "document_id"),
        Index("ix_ver_logs_public_id", "public_document_id"),
    )

    document_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("documents.id", ondelete="SET NULL"), nullable=True
    )
    public_document_id: Mapped[str] = mapped_column(String(64), nullable=False)
    verification_method: Mapped[str] = mapped_column(
        String(32), default="id_lookup", nullable=False
    )  # qr, id_lookup, file_upload
    result_status: Mapped[str] = mapped_column(
        String(32), nullable=False
    )  # VERIFIED, INVALID, MODIFIED, REVOKED, PENDING, NOT_FOUND, UNAVAILABLE
    uploaded_sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    blockchain_confirmed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    requester_ip: Mapped[str | None] = mapped_column(String(64), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(String(512), nullable=True)
    details_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)


class AuditLog(UUIDTimestampMixin, Base):
    __tablename__ = "audit_logs"
    __table_args__ = (
        Index("ix_audit_logs_org_id", "organization_id"),
        Index("ix_audit_logs_actor_id", "actor_user_id"),
        Index("ix_audit_logs_action", "action"),
        Index("ix_audit_logs_seq", "sequence_number"),
    )

    sequence_number: Mapped[int] = mapped_column(Integer, nullable=False)
    actor_user_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    organization_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("organizations.id", ondelete="SET NULL"), nullable=True
    )
    action: Mapped[str] = mapped_column(String(128), nullable=False)
    resource_type: Mapped[str] = mapped_column(String(64), nullable=False)
    resource_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    ip_address: Mapped[str | None] = mapped_column(String(64), nullable=True)
    severity: Mapped[str] = mapped_column(String(24), default="info", nullable=False)
    details_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    previous_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    entry_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)


class Notification(UUIDTimestampMixin, Base):
    __tablename__ = "notifications"
    __table_args__ = (Index("ix_notifications_user_id", "user_id"),)

    user_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=True
    )
    organization_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=True
    )
    recipient_email: Mapped[str] = mapped_column(String(320), nullable=False)
    notification_type: Mapped[str] = mapped_column(String(64), nullable=False)
    subject: Mapped[str] = mapped_column(String(255), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    delivery_status: Mapped[str] = mapped_column(
        String(24), default="queued", nullable=False
    )  # queued, sent, failed
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class AIAnalysisResult(UUIDTimestampMixin, Base):
    __tablename__ = "ai_analysis_results"
    __table_args__ = (Index("ix_ai_analysis_doc_id", "document_id"),)

    document_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False
    )
    version_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("document_versions.id", ondelete="SET NULL"), nullable=True
    )
    ocr_engine: Mapped[str] = mapped_column(String(64), nullable=False)
    extracted_text: Mapped[str] = mapped_column(Text, default="", nullable=False)
    extracted_entities: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    predicted_category: Mapped[str] = mapped_column(String(64), default="other", nullable=False)
    category_confidence: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    duplicate_detected: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    duplicate_matches: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    tampering_risk_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    tampering_flags: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    advisory_summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    is_advisory_only: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
