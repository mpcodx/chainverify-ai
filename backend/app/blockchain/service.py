"""Idempotent blockchain transaction workflow and receipt/confirmation tracking."""

import logging
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.blockchain.client import BlockchainClient
from app.core.config import get_settings
from app.core.exceptions import ConflictError, ServiceUnavailableError
from app.models.blockchain import BlockchainTransaction
from app.models.document import Document

logger = logging.getLogger(__name__)


class BlockchainTransactionService:
    """Manages CREATED -> PENDING -> SUBMITTED -> CONFIRMED/FAILED/REPLACED tx lifecycle."""

    def __init__(self, client: BlockchainClient | None = None) -> None:
        self.client = client or BlockchainClient()
        self.settings = get_settings()

    async def submit_document_registration(
        self,
        db: AsyncSession,
        document: Document,
        document_key_hex: str,
        commitment_hex: str,
        idempotency_key: str,
    ) -> BlockchainTransaction:
        existing_res = await db.execute(
            select(BlockchainTransaction).where(
                BlockchainTransaction.idempotency_key == idempotency_key
            )
        )
        existing = existing_res.scalar_one_or_none()
        if existing is not None:
            if existing.status in {"SUBMITTED", "CONFIRMED", "PENDING"}:
                return existing
            if existing.status == "CONFIRMED":
                raise ConflictError("Document registration already confirmed on-chain")

        tx_row = existing or BlockchainTransaction(
            document_id=document.id,
            organization_id=document.organization_id,
            operation_type="register_document",
            idempotency_key=idempotency_key,
            status="CREATED",
            payload_json={
                "public_document_id": document.public_document_id,
                "document_key": document_key_hex,
                "commitment": commitment_hex,
            },
        )
        if existing is None:
            db.add(tx_row)
            await db.flush()

        tx_row.status = "PENDING"
        try:
            broadcast = self.client.register_document(document_key_hex, commitment_hex)
            tx_row.tx_hash = (
                broadcast.tx_hash
                if broadcast.tx_hash.startswith("0x")
                else f"0x{broadcast.tx_hash}"
            )
            tx_row.from_address = broadcast.from_address
            tx_row.to_address = broadcast.to_address
            tx_row.nonce = broadcast.nonce
            tx_row.status = "SUBMITTED"
            tx_row.submitted_at = datetime.now(UTC)
            document.status = "pending_chain"

            receipt = self.client.check_receipt(tx_row.tx_hash)
            if receipt is not None:
                self._apply_receipt(tx_row, document, receipt)
        except ServiceUnavailableError as exc:
            tx_row.status = "FAILED"
            tx_row.error_message = exc.message
            tx_row.retry_count += 1
            document.status = "failed"
        except Exception as exc:
            tx_row.status = "FAILED"
            tx_row.error_message = str(exc)
            tx_row.retry_count += 1
            document.status = "failed"
            logger.exception("Blockchain registration tx failed for doc=%s", document.public_document_id)

        await db.flush()
        return tx_row

    async def submit_document_revocation(
        self,
        db: AsyncSession,
        document: Document,
        document_key_hex: str,
        reason_hash_hex: str,
        idempotency_key: str,
    ) -> BlockchainTransaction:
        existing_res = await db.execute(
            select(BlockchainTransaction).where(
                BlockchainTransaction.idempotency_key == idempotency_key
            )
        )
        existing = existing_res.scalar_one_or_none()
        if existing is not None:
            return existing

        tx_row = BlockchainTransaction(
            document_id=document.id,
            organization_id=document.organization_id,
            operation_type="revoke_document",
            idempotency_key=idempotency_key,
            status="PENDING",
            payload_json={
                "public_document_id": document.public_document_id,
                "document_key": document_key_hex,
                "reason_hash": reason_hash_hex,
            },
        )
        db.add(tx_row)
        await db.flush()

        try:
            broadcast = self.client.revoke_document(document_key_hex, reason_hash_hex)
            tx_row.tx_hash = (
                broadcast.tx_hash
                if broadcast.tx_hash.startswith("0x")
                else f"0x{broadcast.tx_hash}"
            )
            tx_row.from_address = broadcast.from_address
            tx_row.to_address = broadcast.to_address
            tx_row.nonce = broadcast.nonce
            tx_row.status = "SUBMITTED"
            tx_row.submitted_at = datetime.now(UTC)

            receipt = self.client.check_receipt(tx_row.tx_hash)
            if receipt is not None:
                self._apply_receipt(tx_row, document, receipt, is_revocation=True)
        except Exception as exc:
            tx_row.status = "FAILED"
            tx_row.error_message = str(exc)
            tx_row.retry_count += 1
            logger.exception("Blockchain revocation tx failed for doc=%s", document.public_document_id)

        await db.flush()
        return tx_row

    async def sync_pending_transaction(
        self, db: AsyncSession, tx_row: BlockchainTransaction
    ) -> BlockchainTransaction:
        if tx_row.status not in {"SUBMITTED", "PENDING"} or not tx_row.tx_hash:
            return tx_row
        receipt = self.client.check_receipt(tx_row.tx_hash)
        if receipt is None:
            return tx_row

        doc: Document | None = None
        if tx_row.document_id:
            doc_res = await db.execute(select(Document).where(Document.id == tx_row.document_id))
            doc = doc_res.scalar_one_or_none()

        self._apply_receipt(
            tx_row,
            doc,
            receipt,
            is_revocation=(tx_row.operation_type == "revoke_document"),
        )
        await db.flush()
        return tx_row

    def _apply_receipt(
        self,
        tx_row: BlockchainTransaction,
        document: Document | None,
        receipt: dict,
        is_revocation: bool = False,
    ) -> None:
        tx_row.block_number = receipt["block_number"]
        tx_row.gas_used = receipt["gas_used"]
        tx_row.confirmations = receipt["confirmations"]
        if receipt["status"] == 0:
            tx_row.status = "FAILED"
            tx_row.error_message = "EVM transaction reverted on-chain"
            if document is not None and not is_revocation:
                document.status = "failed"
            return

        if receipt["confirmations"] >= self.settings.blockchain_confirmations_required:
            tx_row.status = "CONFIRMED"
            tx_row.confirmed_at = datetime.now(UTC)
            if document is not None:
                if is_revocation:
                    document.status = "revoked"
                else:
                    document.status = "issued"
                    if document.issued_at is None:
                        document.issued_at = datetime.now(UTC)
