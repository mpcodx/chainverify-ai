"""Module H: Cryptographic & On-Chain Public Document Verification Service."""

from datetime import UTC, datetime

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.blockchain.client import BlockchainClient
from app.core.config import get_settings
from app.core.exceptions import ServiceUnavailableError
from app.models.analytics import VerificationLog
from app.models.blockchain import BlockchainTransaction
from app.models.document import (
    Document,
    DocumentCommitment,
    DocumentRevocation,
    DocumentVersion,
)
from app.models.organization import Organization
from app.schemas.document import VerificationResponse
from app.security.crypto import decrypt_bytes
from app.security.hashing import compute_commitment_hex, verify_document_commitment
from app.services.qr_service import validate_public_document_id


async def verify_document_public(
    db: AsyncSession,
    public_document_id: str,
    uploaded_bytes: bytes | None = None,
    uploaded_sha256: str | None = None,
    method: str = "id_lookup",
    requester_ip: str | None = None,
    user_agent: str | None = None,
) -> VerificationResponse:
    settings = get_settings()
    cleaned_id = validate_public_document_id(public_document_id)

    doc_res = await db.execute(
        select(Document).where(Document.public_document_id == cleaned_id)
    )
    doc = doc_res.scalar_one_or_none()
    if doc is None:
        db.add(
            VerificationLog(
                public_document_id=cleaned_id,
                verification_method=method,
                result_status="NOT_FOUND",
                requester_ip=requester_ip,
                user_agent=user_agent[:512] if user_agent else None,
            )
        )
        await db.commit()
        return VerificationResponse(
            status="NOT_FOUND",
            public_document_id=cleaned_id,
            message="No document record matches this identifier.",
        )

    if doc.qr_access_revoked or not doc.sharing_enabled:
        return VerificationResponse(
            status="INVALID",
            public_document_id=cleaned_id,
            document_title=doc.title,
            message="Public verification access has been disabled by policy or owner.",
        )

    org_res = await db.execute(select(Organization).where(Organization.id == doc.organization_id))
    org = org_res.scalar_one_or_none()

    comm_res = await db.execute(
        select(DocumentCommitment)
        .where(DocumentCommitment.document_id == doc.id)
        .order_by(desc(DocumentCommitment.created_at))
        .limit(1)
    )
    commitment = comm_res.scalar_one_or_none()

    ver_res = await db.execute(
        select(DocumentVersion).where(
            DocumentVersion.document_id == doc.id,
            DocumentVersion.version_number == doc.current_version,
        )
    )
    version = ver_res.scalar_one_or_none()

    rev_res = await db.execute(
        select(DocumentRevocation).where(DocumentRevocation.document_id == doc.id)
    )
    revocation = rev_res.scalar_one_or_none()

    tx_res = await db.execute(
        select(BlockchainTransaction)
        .where(
            BlockchainTransaction.document_id == doc.id,
            BlockchainTransaction.operation_type == "register_document",
        )
        .order_by(desc(BlockchainTransaction.created_at))
        .limit(1)
    )
    tx_row = tx_res.scalar_one_or_none()

    if commitment is None or version is None:
        return VerificationResponse(
            status="PENDING",
            public_document_id=cleaned_id,
            document_title=doc.title,
            document_type=doc.document_type,
            issuer_name=org.name if org else None,
            message="Document has been uploaded but not yet issued with a cryptographic commitment.",
        )

    # Check optional file comparison first using decrypted salt and constant-time equality
    file_hash_matched: bool | None = None
    computed_sha256: str | None = None
    salt = decrypt_bytes(commitment.salt_encrypted)
    if uploaded_bytes is not None:
        is_match, computed_sha256, _ = verify_document_commitment(
            uploaded_bytes, salt, commitment.commitment_hex
        )
        file_hash_matched = is_match
        if not is_match:
            db.add(
                VerificationLog(
                    document_id=doc.id,
                    public_document_id=cleaned_id,
                    verification_method="file_upload",
                    result_status="MODIFIED",
                    uploaded_sha256=computed_sha256,
                    blockchain_confirmed=False,
                    requester_ip=requester_ip,
                    user_agent=user_agent[:512] if user_agent else None,
                )
            )
            await db.commit()
            return VerificationResponse(
                status="MODIFIED",
                public_document_id=cleaned_id,
                document_title=doc.title,
                document_type=doc.document_type,
                issuer_name=org.name if org else None,
                issuer_verified=bool(org and org.verification_status == "approved"),
                commitment_hex=commitment.commitment_hex,
                tx_hash=tx_row.tx_hash if tx_row else None,
                file_hash_matched=False,
                message="Uploaded file cryptographic fingerprint does NOT match the issued commitment.",
            )
    elif uploaded_sha256 is not None:
        digest_bytes = bytes.fromhex(uploaded_sha256.lower())
        recomputed = compute_commitment_hex(digest_bytes, salt)
        file_hash_matched = recomputed.lower() == commitment.commitment_hex.lower()
        computed_sha256 = uploaded_sha256.lower()
        if not file_hash_matched:
            db.add(
                VerificationLog(
                    document_id=doc.id,
                    public_document_id=cleaned_id,
                    verification_method=method,
                    result_status="MODIFIED",
                    uploaded_sha256=computed_sha256,
                    blockchain_confirmed=False,
                    requester_ip=requester_ip,
                )
            )
            await db.commit()
            return VerificationResponse(
                status="MODIFIED",
                public_document_id=cleaned_id,
                document_title=doc.title,
                issuer_name=org.name if org else None,
                commitment_hex=commitment.commitment_hex,
                file_hash_matched=False,
                message="Provided SHA-256 digest does not match the issued commitment.",
            )

    # Never report VERIFIED purely from a DB row; verify against EVM smart contract
    if not settings.blockchain_enabled:
        status_out = "REVOKED" if revocation else "UNAVAILABLE"
        msg = (
            "Document has been revoked by the issuing organization."
            if revocation
            else "Blockchain RPC verification is unavailable/disabled; database state alone cannot verify authenticity."
        )
        db.add(
            VerificationLog(
                document_id=doc.id,
                public_document_id=cleaned_id,
                verification_method=method,
                result_status=status_out,
                uploaded_sha256=computed_sha256,
                blockchain_confirmed=False,
                requester_ip=requester_ip,
            )
        )
        await db.commit()
        return VerificationResponse(
            status=status_out,
            public_document_id=cleaned_id,
            document_title=doc.title,
            document_type=doc.document_type,
            issuer_name=org.name if org else None,
            issuer_verified=bool(org and org.verification_status == "approved"),
            issued_at=doc.issued_at,
            revoked_at=revocation.revoked_at if revocation else None,
            revocation_reason=revocation.reason if revocation else None,
            commitment_hex=commitment.commitment_hex,
            tx_hash=tx_row.tx_hash if tx_row else None,
            blockchain_checked=False,
            file_hash_matched=file_hash_matched,
            message=msg,
        )

    bc_client = BlockchainClient()
    try:
        chain_res = bc_client.verify_document_on_chain(
            commitment.document_key_hex, commitment.commitment_hex
        )
    except ServiceUnavailableError as exc:
        db.add(
            VerificationLog(
                document_id=doc.id,
                public_document_id=cleaned_id,
                verification_method=method,
                result_status="UNAVAILABLE",
                uploaded_sha256=computed_sha256,
                blockchain_confirmed=False,
                requester_ip=requester_ip,
                details_json={"error": exc.message},
            )
        )
        await db.commit()
        return VerificationResponse(
            status="UNAVAILABLE",
            public_document_id=cleaned_id,
            document_title=doc.title,
            issuer_name=org.name if org else None,
            commitment_hex=commitment.commitment_hex,
            tx_hash=tx_row.tx_hash if tx_row else None,
            blockchain_checked=False,
            file_hash_matched=file_hash_matched,
            message=f"Blockchain network temporarily unavailable: {exc.message}",
        )

    confirmations = 0
    if tx_row and tx_row.block_number:
        confirmations = max(0, chain_res.current_block - tx_row.block_number + 1)

    if chain_res.revoked or revocation is not None:
        final_status = "REVOKED"
        msg = "Document commitment is anchored on-chain but has been REVOKED."
    elif not chain_res.exists:
        if tx_row and tx_row.status in {"CREATED", "PENDING", "SUBMITTED"}:
            final_status = "PENDING"
            msg = "Document transaction is awaiting confirmation on-chain."
        else:
            final_status = "INVALID"
            msg = "Document commitment was not found on the blockchain registry."
    elif not chain_res.valid:
        final_status = "INVALID"
        msg = "On-chain commitment verification failed."
    elif confirmations < settings.blockchain_confirmations_required and tx_row is not None:
        final_status = "PENDING"
        msg = f"Awaiting required confirmations ({confirmations}/{settings.blockchain_confirmations_required})."
    else:
        final_status = "VERIFIED"
        msg = "Cryptographic commitment verified on Ethereum smart contract."

    db.add(
        VerificationLog(
            document_id=doc.id,
            public_document_id=cleaned_id,
            verification_method=method,
            result_status=final_status,
            uploaded_sha256=computed_sha256,
            blockchain_confirmed=(final_status == "VERIFIED"),
            requester_ip=requester_ip,
            user_agent=user_agent[:512] if user_agent else None,
        )
    )
    await db.commit()

    return VerificationResponse(
        status=final_status,
        public_document_id=cleaned_id,
        document_title=doc.title,
        document_type=doc.document_type,
        issuer_name=org.name if org else None,
        issuer_verified=bool(org and org.verification_status == "approved"),
        issuer_wallet=chain_res.issuer,
        issued_at=datetime.fromtimestamp(chain_res.issued_at, tz=UTC)
        if chain_res.issued_at
        else doc.issued_at,
        revoked_at=datetime.fromtimestamp(chain_res.revoked_at, tz=UTC)
        if chain_res.revoked_at
        else (revocation.revoked_at if revocation else None),
        revocation_reason=revocation.reason if revocation else None,
        commitment_hex=commitment.commitment_hex,
        tx_hash=tx_row.tx_hash if tx_row else None,
        block_number=tx_row.block_number if tx_row else None,
        confirmations=confirmations,
        blockchain_checked=True,
        file_hash_matched=file_hash_matched,
        message=msg,
    )
