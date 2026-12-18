"""Blockchain Network, Contract, Transaction, and Event models."""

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


class BlockchainNetwork(UUIDTimestampMixin, Base):
    __tablename__ = "blockchain_networks"

    name: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    chain_id: Mapped[int] = mapped_column(Integer, unique=True, nullable=False)
    rpc_url_masked: Mapped[str] = mapped_column(String(255), nullable=False)
    explorer_base_url: Mapped[str | None] = mapped_column(String(255), nullable=True)
    confirmations_required: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    is_testnet: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class BlockchainContract(UUIDTimestampMixin, Base):
    __tablename__ = "blockchain_contracts"
    __table_args__ = (UniqueConstraint("network_id", "address"),)

    network_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("blockchain_networks.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    address: Mapped[str] = mapped_column(String(64), nullable=False)
    abi_version: Mapped[str] = mapped_column(String(32), default="1.0.0", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class BlockchainTransaction(UUIDTimestampMixin, Base):
    __tablename__ = "blockchain_transactions"
    __table_args__ = (
        Index("ix_bc_tx_status", "status"),
        Index("ix_bc_tx_hash", "tx_hash"),
        Index("ix_bc_tx_idempotency", "idempotency_key"),
    )

    network_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("blockchain_networks.id", ondelete="SET NULL"), nullable=True
    )
    contract_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("blockchain_contracts.id", ondelete="SET NULL"), nullable=True
    )
    document_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("documents.id", ondelete="SET NULL"), nullable=True
    )
    organization_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("organizations.id", ondelete="SET NULL"), nullable=True
    )
    operation_type: Mapped[str] = mapped_column(
        String(48), nullable=False
    )  # register_document, revoke_document, authorize_issuer, revoke_issuer
    idempotency_key: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    tx_hash: Mapped[str | None] = mapped_column(String(80), unique=True, nullable=True)
    from_address: Mapped[str | None] = mapped_column(String(64), nullable=True)
    to_address: Mapped[str | None] = mapped_column(String(64), nullable=True)
    nonce: Mapped[int | None] = mapped_column(Integer, nullable=True)
    gas_used: Mapped[int | None] = mapped_column(Integer, nullable=True)
    block_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    confirmations: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    status: Mapped[str] = mapped_column(
        String(24), default="CREATED", nullable=False
    )  # CREATED, PENDING, SUBMITTED, CONFIRMED, FAILED, REPLACED
    retry_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    payload_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class BlockchainEvent(UUIDTimestampMixin, Base):
    __tablename__ = "blockchain_events"
    __table_args__ = (
        UniqueConstraint("tx_hash", "log_index"),
        Index("ix_bc_events_name", "event_name"),
    )

    network_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("blockchain_networks.id", ondelete="SET NULL"), nullable=True
    )
    contract_address: Mapped[str] = mapped_column(String(64), nullable=False)
    tx_hash: Mapped[str] = mapped_column(String(80), nullable=False)
    log_index: Mapped[int] = mapped_column(Integer, nullable=False)
    block_number: Mapped[int] = mapped_column(Integer, nullable=False)
    event_name: Mapped[str] = mapped_column(String(64), nullable=False)
    args_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    processed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
