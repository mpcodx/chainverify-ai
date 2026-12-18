"""Document upload, bulk upload, issuance, download, QR, revocation, and history endpoints."""

from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, Query, Response, UploadFile
from sqlalchemy import desc, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.exceptions import AuthorizationError, NotFoundError
from app.models.analytics import AuditLog, VerificationLog
from app.models.auth import User
from app.models.blockchain import BlockchainTransaction
from app.models.document import Document, DocumentCommitment, DocumentRevocation, DocumentVersion
from app.models.organization import OrganizationMember
from app.schemas.common import PaginatedResponse
from app.schemas.document import (
    DocumentIssueRequest,
    DocumentResponse,
    DocumentRevokeRequest,
    DocumentSharingUpdateRequest,
)
from app.security.rbac import get_current_user, get_optional_user, get_org_membership
from app.services.document_service import issue_document, revoke_document, upload_document
from app.services.qr_service import build_verification_url, generate_qr_png, generate_qr_svg
from app.services.storage_service import StorageService

router = APIRouter(prefix="/documents", tags=["Documents"])


async def _enrich_document(db: AsyncSession, doc: Document) -> DocumentResponse:
    ver = (
        await db.execute(
            select(DocumentVersion).where(
                DocumentVersion.document_id == doc.id,
                DocumentVersion.version_number == doc.current_version,
            )
        )
    ).scalar_one_or_none()
    comm = (
        await db.execute(
            select(DocumentCommitment)
            .where(DocumentCommitment.document_id == doc.id)
            .order_by(desc(DocumentCommitment.created_at))
            .limit(1)
        )
    ).scalar_one_or_none()
    tx = (
        await db.execute(
            select(BlockchainTransaction)
            .where(
                BlockchainTransaction.document_id == doc.id,
                BlockchainTransaction.operation_type == "register_document",
            )
            .order_by(desc(BlockchainTransaction.created_at))
            .limit(1)
        )
    ).scalar_one_or_none()

    resp = DocumentResponse.model_validate(doc)
    resp.sha256_digest = ver.sha256_digest if ver else None
    resp.commitment_hex = comm.commitment_hex if comm else None
    resp.tx_hash = tx.tx_hash if tx else None
    resp.tx_status = tx.status if tx else None
    resp.verification_url = build_verification_url(doc.public_document_id)
    return resp


@router.post("/upload", response_model=DocumentResponse, status_code=201)
async def upload_single_document(
    organization_id: UUID = Form(...),
    title: str = Form(...),
    document_type: str = Form(default="certificate"),
    owner_email: str | None = Form(default=None),
    owner_name: str | None = Form(default=None),
    certificate_number: str | None = Form(default=None),
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DocumentResponse:
    data = await file.read()
    doc, _ = await upload_document(
        db=db,
        actor=user,
        organization_id=organization_id,
        title=title,
        document_type=document_type,
        filename=file.filename or "document.pdf",
        file_bytes=data,
        owner_email=owner_email,
        owner_name=owner_name,
        certificate_number=certificate_number,
    )
    return await _enrich_document(db, doc)


@router.post("/bulk-upload", response_model=list[DocumentResponse], status_code=201)
async def bulk_upload_documents(
    organization_id: UUID = Form(...),
    document_type: str = Form(default="certificate"),
    files: list[UploadFile] = File(...),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[DocumentResponse]:
    results: list[DocumentResponse] = []
    for f in files:
        data = await f.read()
        title = (f.filename or "Untitled Document").rsplit(".", 1)[0]
        doc, _ = await upload_document(
            db=db,
            actor=user,
            organization_id=organization_id,
            title=title,
            document_type=document_type,
            filename=f.filename or "document.pdf",
            file_bytes=data,
        )
        results.append(await _enrich_document(db, doc))
    return results


@router.post("/issue", response_model=DocumentResponse)
async def issue_document_endpoint(
    body: DocumentIssueRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DocumentResponse:
    doc, _, _ = await issue_document(
        db=db,
        actor=user,
        document_id=body.document_id,
        owner_email=body.owner_email,
        owner_name=body.owner_name,
        certificate_number=body.certificate_number,
        metadata=body.metadata,
    )
    return await _enrich_document(db, doc)


@router.get("", response_model=PaginatedResponse[DocumentResponse])
async def list_documents(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    status: str | None = None,
    search: str | None = None,
    organization_id: UUID | None = None,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PaginatedResponse[DocumentResponse]:
    stmt = select(Document).where(Document.deleted_at.is_(None))
    count_stmt = select(func.count(Document.id)).where(Document.deleted_at.is_(None))

    if user.platform_role != "super_admin":
        member_orgs = select(OrganizationMember.organization_id).where(
            OrganizationMember.user_id == user.id,
            OrganizationMember.is_active.is_(True),
        )
        access_filter = or_(
            Document.organization_id.in_(member_orgs),
            Document.owner_user_id == user.id,
            Document.owner_email == user.email,
        )
        stmt = stmt.where(access_filter)
        count_stmt = count_stmt.where(access_filter)

    if organization_id is not None:
        stmt = stmt.where(Document.organization_id == organization_id)
        count_stmt = count_stmt.where(Document.organization_id == organization_id)
    if status:
        stmt = stmt.where(Document.status == status)
        count_stmt = count_stmt.where(Document.status == status)
    if search:
        pattern = f"%{search.strip()}%"
        search_filter = or_(
            Document.title.ilike(pattern),
            Document.public_document_id.ilike(pattern),
            Document.certificate_number.ilike(pattern),
        )
        stmt = stmt.where(search_filter)
        count_stmt = count_stmt.where(search_filter)

    total = (await db.execute(count_stmt)).scalar_one()
    docs = (
        await db.execute(
            stmt.order_by(Document.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).scalars().all()

    enriched = [await _enrich_document(db, d) for d in docs]
    return PaginatedResponse(items=enriched, total=int(total), page=page, page_size=page_size)


async def _authorize_doc_read(db: AsyncSession, doc: Document, user: User) -> None:
    if user.platform_role == "super_admin":
        return
    if doc.owner_user_id == user.id or (doc.owner_email and doc.owner_email == user.email):
        return
    await get_org_membership(db, doc.organization_id, user)


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(
    document_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DocumentResponse:
    doc = (await db.execute(select(Document).where(Document.id == document_id))).scalar_one_or_none()
    if doc is None:
        raise NotFoundError("Document not found")
    await _authorize_doc_read(db, doc, user)
    return await _enrich_document(db, doc)


@router.get("/{document_id}/download")
async def download_document(
    document_id: UUID,
    user: User | None = Depends(get_optional_user),
    db: AsyncSession = Depends(get_db),
) -> Response:
    doc = (await db.execute(select(Document).where(Document.id == document_id))).scalar_one_or_none()
    if doc is None:
        raise NotFoundError("Document not found")

    if user is None:
        if not doc.allow_public_download:
            raise AuthorizationError("Authentication required to download this document")
    else:
        await _authorize_doc_read(db, doc, user)
        if doc.owner_user_id == user.id and not doc.allow_owner_download:
            raise AuthorizationError("Owner download is disabled for this document")

    ver = (
        await db.execute(
            select(DocumentVersion).where(
                DocumentVersion.document_id == doc.id,
                DocumentVersion.version_number == doc.current_version,
            )
        )
    ).scalar_one_or_none()
    if ver is None:
        raise NotFoundError("Document version not found")

    content = StorageService().get_object(ver.storage_key)
    return Response(
        content=content,
        media_type=ver.mime_type,
        headers={
            "Content-Disposition": f'attachment; filename="{ver.sanitized_filename}"',
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.get("/{document_id}/qr")
async def get_document_qr(
    document_id: UUID,
    fmt: str = Query(default="png", pattern="^(png|svg)$"),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Response:
    doc = (await db.execute(select(Document).where(Document.id == document_id))).scalar_one_or_none()
    if doc is None:
        raise NotFoundError("Document not found")
    await _authorize_doc_read(db, doc, user)

    if fmt == "svg":
        svg_bytes = generate_qr_svg(doc.public_document_id)
        return Response(content=svg_bytes, media_type="image/svg+xml")
    png_bytes = generate_qr_png(doc.public_document_id)
    return Response(content=png_bytes, media_type="image/png")


@router.post("/{document_id}/revoke", response_model=DocumentResponse)
async def revoke_document_endpoint(
    document_id: UUID,
    body: DocumentRevokeRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DocumentResponse:
    doc, _ = await revoke_document(db, user, document_id, body.reason)
    return await _enrich_document(db, doc)


@router.patch("/{document_id}/sharing", response_model=DocumentResponse)
async def update_sharing_settings(
    document_id: UUID,
    body: DocumentSharingUpdateRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DocumentResponse:
    doc = (await db.execute(select(Document).where(Document.id == document_id))).scalar_one_or_none()
    if doc is None:
        raise NotFoundError("Document not found")
    await _authorize_doc_read(db, doc, user)

    doc.sharing_enabled = body.sharing_enabled
    doc.allow_public_download = body.allow_public_download
    doc.allow_owner_download = body.allow_owner_download
    await db.commit()
    await db.refresh(doc)
    return await _enrich_document(db, doc)


@router.get("/{document_id}/history")
async def get_document_history(
    document_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    doc = (await db.execute(select(Document).where(Document.id == document_id))).scalar_one_or_none()
    if doc is None:
        raise NotFoundError("Document not found")
    await _authorize_doc_read(db, doc, user)

    txs = (
        await db.execute(
            select(BlockchainTransaction)
            .where(BlockchainTransaction.document_id == doc.id)
            .order_by(BlockchainTransaction.created_at.desc())
        )
    ).scalars().all()
    verifications = (
        await db.execute(
            select(VerificationLog)
            .where(VerificationLog.document_id == doc.id)
            .order_by(VerificationLog.created_at.desc())
            .limit(50)
        )
    ).scalars().all()
    rev = (
        await db.execute(
            select(DocumentRevocation).where(DocumentRevocation.document_id == doc.id)
        )
    ).scalar_one_or_none()
    audits = (
        await db.execute(
            select(AuditLog)
            .where(AuditLog.resource_id == doc.public_document_id)
            .order_by(AuditLog.sequence_number.desc())
            .limit(50)
        )
    ).scalars().all()

    return {
        "document_id": str(doc.id),
        "public_document_id": doc.public_document_id,
        "status": doc.status,
        "transactions": [
            {
                "id": str(t.id),
                "operation": t.operation_type,
                "status": t.status,
                "tx_hash": t.tx_hash,
                "block_number": t.block_number,
                "confirmations": t.confirmations,
                "created_at": t.created_at.isoformat(),
            }
            for t in txs
        ],
        "revocation": (
            {
                "reason": rev.reason,
                "reason_hash_hex": rev.reason_hash_hex,
                "revoked_at": rev.revoked_at.isoformat(),
            }
            if rev
            else None
        ),
        "verifications": [
            {
                "method": v.verification_method,
                "status": v.result_status,
                "blockchain_confirmed": v.blockchain_confirmed,
                "created_at": v.created_at.isoformat(),
            }
            for v in verifications
        ],
        "audit_events": [
            {
                "sequence_number": a.sequence_number,
                "action": a.action,
                "entry_hash": a.entry_hash,
                "created_at": a.created_at.isoformat(),
            }
            for a in audits
        ],
    }
