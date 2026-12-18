"""Document Upload, Salted Commitment Issuance, Download, and Revocation Service."""

import secrets
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.blockchain.service import BlockchainTransactionService
from app.core.config import get_settings
from app.core.exceptions import AuthorizationError, ConflictError, NotFoundError
from app.models.auth import User
from app.models.blockchain import BlockchainTransaction
from app.models.document import (
    Document,
    DocumentCommitment,
    DocumentRevocation,
    DocumentVersion,
)
from app.models.organization import Organization
from app.security.crypto import encrypt_bytes
from app.security.file_validation import validate_uploaded_file
from app.security.hashing import (
    compute_commitment_hex,
    compute_document_key_hex,
    compute_reason_hash_hex,
    compute_sha256_bytes,
    generate_salt,
)
from app.security.rbac import get_org_membership
from app.services.audit_service import record_audit_event
from app.services.notification_service import queue_notification
from app.services.storage_service import StorageService


def _generate_public_doc_id() -> str:
    year = datetime.now(UTC).year
    suffix = secrets.token_hex(4).upper()
    return f"CV-{year}-{suffix}"


async def upload_document(
    db: AsyncSession,
    actor: User,
    organization_id: UUID,
    title: str,
    document_type: str,
    filename: str,
    file_bytes: bytes,
    owner_email: str | None = None,
    owner_name: str | None = None,
    certificate_number: str | None = None,
    metadata_json: dict | None = None,
) -> tuple[Document, DocumentVersion]:
    await get_org_membership(db, organization_id, actor, require_issue=True)

    org_res = await db.execute(select(Organization).where(Organization.id == organization_id))
    org = org_res.scalar_one_or_none()
    if org is None or org.is_suspended:
        raise AuthorizationError("Organization is unavailable or suspended")

    validated = validate_uploaded_file(filename, file_bytes)
    storage = StorageService()
    storage_key = storage.put_object(
        prefix=f"documents/{organization_id}",
        filename=validated.sanitized_filename,
        content=file_bytes,
        content_type=validated.detected_mime_type,
    )
    sha256_hex = compute_sha256_bytes(file_bytes).hex()

    owner_user_id: UUID | None = None
    if owner_email:
        owner_res = await db.execute(select(User).where(User.email == owner_email.strip().lower()))
        owner = owner_res.scalar_one_or_none()
        if owner:
            owner_user_id = owner.id

    public_doc_id = _generate_public_doc_id()
    doc = Document(
        public_document_id=public_doc_id,
        organization_id=organization_id,
        uploaded_by_user_id=actor.id,
        owner_user_id=owner_user_id,
        owner_email=owner_email.strip().lower() if owner_email else None,
        owner_name=owner_name,
        title=title.strip(),
        document_type=document_type,
        certificate_number=certificate_number,
        metadata_json=metadata_json or {},
        status="uploaded",
        current_version=1,
    )
    db.add(doc)
    await db.flush()

    version = DocumentVersion(
        document_id=doc.id,
        version_number=1,
        original_filename=filename[:255],
        sanitized_filename=validated.sanitized_filename,
        storage_key=storage_key,
        mime_type=validated.detected_mime_type,
        file_size_bytes=validated.file_size_bytes,
        sha256_digest=sha256_hex,
        malware_scan_status=validated.malware_scan_status,
        uploaded_by_user_id=actor.id,
    )
    db.add(version)

    await record_audit_event(
        db,
        action="document.uploaded",
        resource_type="document",
        resource_id=doc.public_document_id,
        actor_user_id=actor.id,
        organization_id=organization_id,
        details={
            "sha256": sha256_hex,
            "mime_type": validated.detected_mime_type,
            "size_bytes": validated.file_size_bytes,
        },
    )
    await db.commit()
    await db.refresh(doc)
    await db.refresh(version)
    return doc, version


async def issue_document(
    db: AsyncSession,
    actor: User,
    document_id: UUID,
    owner_email: str | None = None,
    owner_name: str | None = None,
    certificate_number: str | None = None,
    metadata: dict | None = None,
) -> tuple[Document, DocumentCommitment, BlockchainTransaction | None]:
    doc_res = await db.execute(select(Document).where(Document.id == document_id))
    doc = doc_res.scalar_one_or_none()
    if doc is None:
        raise NotFoundError("Document not found")

    await get_org_membership(db, doc.organization_id, actor, require_issue=True)

    org_res = await db.execute(select(Organization).where(Organization.id == doc.organization_id))
    org = org_res.scalar_one_or_none()
    if org is None or org.verification_status != "approved" or org.is_suspended:
        raise AuthorizationError(
            "Organization must be KYB-approved and active before issuing documents"
        )

    if doc.status in {"issued", "revoked"}:
        raise ConflictError(f"Document cannot be issued in status '{doc.status}'")

    if owner_email:
        doc.owner_email = owner_email.strip().lower()
        owner_res = await db.execute(select(User).where(User.email == doc.owner_email))
        owner = owner_res.scalar_one_or_none()
        if owner:
            doc.owner_user_id = owner.id
    if owner_name:
        doc.owner_name = owner_name
    if certificate_number:
        doc.certificate_number = certificate_number
    if metadata:
        doc.metadata_json = {**doc.metadata_json, **metadata}

    ver_res = await db.execute(
        select(DocumentVersion).where(
            DocumentVersion.document_id == doc.id,
            DocumentVersion.version_number == doc.current_version,
        )
    )
    version = ver_res.scalar_one()

    # Reuse existing commitment if retrying a failed/pending issuance, else generate fresh salt
    comm_res = await db.execute(
        select(DocumentCommitment).where(DocumentCommitment.version_id == version.id)
    )
    commitment_row = comm_res.scalar_one_or_none()
    if commitment_row is None:
        digest_bytes = bytes.fromhex(version.sha256_digest)
        salt = generate_salt()
        commitment_hex = compute_commitment_hex(digest_bytes, salt)
        doc_key_hex = compute_document_key_hex(doc.public_document_id)
        commitment_row = DocumentCommitment(
            document_id=doc.id,
            version_id=version.id,
            document_digest_hex=version.sha256_digest,
            salt_encrypted=encrypt_bytes(salt),
            commitment_hex=commitment_hex,
            document_key_hex=doc_key_hex,
        )
        db.add(commitment_row)
        await db.flush()

    settings = get_settings()
    tx_row: BlockchainTransaction | None = None
    if settings.blockchain_enabled:
        bc_service = BlockchainTransactionService()
        tx_row = await bc_service.submit_document_registration(
            db=db,
            document=doc,
            document_key_hex=commitment_row.document_key_hex,
            commitment_hex=commitment_row.commitment_hex,
            idempotency_key=f"register:{doc.id}:v{version.version_number}",
        )
    else:
        doc.status = "pending_chain"

    if doc.owner_email:
        await queue_notification(
            db,
            recipient_email=doc.owner_email,
            notification_type="document_issued",
            subject=f"Digital Credential Issued: {doc.title}",
            body=(
                f"A digital credential ({doc.public_document_id}) has been prepared by {org.name}.\n"
                f"Verification link: {settings.public_verification_base_url.rstrip('/')}/{doc.public_document_id}\n"
            ),
            user_id=doc.owner_user_id,
            organization_id=org.id,
        )

    await record_audit_event(
        db,
        action="document.issued",
        resource_type="document",
        resource_id=doc.public_document_id,
        actor_user_id=actor.id,
        organization_id=doc.organization_id,
        details={
            "commitment_hex": commitment_row.commitment_hex,
            "tx_status": tx_row.status if tx_row else "pending_chain",
            "tx_hash": tx_row.tx_hash if tx_row else None,
        },
    )
    await db.commit()
    await db.refresh(doc)
    await db.refresh(commitment_row)
    return doc, commitment_row, tx_row


async def revoke_document(
    db: AsyncSession,
    actor: User,
    document_id: UUID,
    reason: str,
) -> tuple[Document, DocumentRevocation]:
    doc_res = await db.execute(select(Document).where(Document.id == document_id))
    doc = doc_res.scalar_one_or_none()
    if doc is None:
        raise NotFoundError("Document not found")

    await get_org_membership(db, doc.organization_id, actor, require_revoke=True)

    existing_rev = await db.execute(
        select(DocumentRevocation).where(DocumentRevocation.document_id == doc.id)
    )
    if existing_rev.scalar_one_or_none() is not None or doc.status == "revoked":
        raise ConflictError("Document is already revoked")

    comm_res = await db.execute(
        select(DocumentCommitment).where(DocumentCommitment.document_id == doc.id)
    )
    commitment = comm_res.scalar_one_or_none()

    reason_hash = compute_reason_hash_hex(reason)
    tx_row: BlockchainTransaction | None = None
    settings = get_settings()
    if settings.blockchain_enabled and commitment is not None:
        bc_service = BlockchainTransactionService()
        tx_row = await bc_service.submit_document_revocation(
            db=db,
            document=doc,
            document_key_hex=commitment.document_key_hex,
            reason_hash_hex=reason_hash,
            idempotency_key=f"revoke:{doc.id}",
        )

    now = datetime.now(UTC)
    doc.status = "revoked"
    rev = DocumentRevocation(
        document_id=doc.id,
        revoked_by_user_id=actor.id,
        reason=reason.strip(),
        reason_hash_hex=reason_hash,
        revoked_at=now,
        blockchain_tx_id=tx_row.id if tx_row else None,
    )
    db.add(rev)

    if doc.owner_email:
        await queue_notification(
            db,
            recipient_email=doc.owner_email,
            notification_type="document_revoked",
            subject=f"Document Revoked: {doc.public_document_id}",
            body=f"Your document ({doc.title}) has been revoked. Reason: {reason}",
            user_id=doc.owner_user_id,
            organization_id=doc.organization_id,
        )

    await record_audit_event(
        db,
        action="document.revoked",
        resource_type="document",
        resource_id=doc.public_document_id,
        actor_user_id=actor.id,
        organization_id=doc.organization_id,
        severity="warning",
        details={"reason_hash": reason_hash, "tx_hash": tx_row.tx_hash if tx_row else None},
    )
    await db.commit()
    await db.refresh(doc)
    await db.refresh(rev)
    return doc, rev
