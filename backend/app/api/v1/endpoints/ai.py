"""AI Document Intelligence endpoints (OCR, classification, duplicate & tampering analysis)."""

from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.intelligence import run_document_intelligence
from app.core.config import get_settings
from app.core.database import get_db
from app.core.exceptions import NotFoundError
from app.models.analytics import AIAnalysisResult
from app.models.auth import User
from app.models.document import Document, DocumentVersion
from app.schemas.document import AIAnalysisResponse, AIAnalyzeRequest
from app.security.rbac import get_current_user, get_org_membership
from app.services.audit_service import record_audit_event
from app.services.storage_service import StorageService

router = APIRouter(prefix="/ai", tags=["AI Document Intelligence"])


@router.post("/documents/analyze", response_model=AIAnalysisResponse, status_code=201)
async def analyze_document(
    body: AIAnalyzeRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> AIAnalysisResponse:
    doc = (
        await db.execute(select(Document).where(Document.id == body.document_id))
    ).scalar_one_or_none()
    if doc is None:
        raise NotFoundError("Document not found")

    await get_org_membership(db, doc.organization_id, user)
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

    file_bytes = StorageService().get_object(ver.storage_key)

    # Fetch existing organization documents + prior AI text for duplicate detection
    existing_docs = (
        await db.execute(
            select(Document, DocumentVersion)
            .join(DocumentVersion, DocumentVersion.document_id == Document.id)
            .where(
                Document.organization_id == doc.organization_id,
                Document.id != doc.id,
                DocumentVersion.version_number == Document.current_version,
            )
            .limit(100)
        )
    ).all()

    existing_records = []
    for other_doc, other_ver in existing_docs:
        prior_ai = (
            await db.execute(
                select(AIAnalysisResult.extracted_text)
                .where(AIAnalysisResult.document_id == other_doc.id)
                .order_by(desc(AIAnalysisResult.created_at))
                .limit(1)
            )
        ).scalar_one_or_none()
        existing_records.append(
            {
                "document_id": str(other_doc.id),
                "public_document_id": other_doc.public_document_id,
                "sha256": other_ver.sha256_digest,
                "certificate_number": other_doc.certificate_number,
                "extracted_text": prior_ai or "",
            }
        )

    settings = get_settings()
    output = run_document_intelligence(
        file_bytes=file_bytes,
        mime_type=ver.mime_type,
        filename=ver.sanitized_filename,
        sha256_hex=ver.sha256_digest,
        certificate_number=doc.certificate_number,
        existing_records=existing_records,
        similarity_threshold=settings.ai_duplicate_similarity_threshold,
    )

    record = AIAnalysisResult(
        document_id=doc.id,
        version_id=ver.id,
        ocr_engine=output.ocr_engine,
        extracted_text=output.extracted_text,
        extracted_entities=output.extracted_entities,
        predicted_category=output.predicted_category,
        category_confidence=output.category_confidence,
        duplicate_detected=output.duplicate_detected,
        duplicate_matches=output.duplicate_matches,
        tampering_risk_score=output.tampering_risk_score,
        tampering_flags=output.tampering_flags,
        advisory_summary=output.advisory_summary,
        is_advisory_only=True,
    )
    db.add(record)
    await record_audit_event(
        db,
        action="ai.document_analyzed",
        resource_type="document",
        resource_id=doc.public_document_id,
        actor_user_id=user.id,
        organization_id=doc.organization_id,
        details={
            "predicted_category": output.predicted_category,
            "duplicate_detected": output.duplicate_detected,
            "tampering_risk_score": output.tampering_risk_score,
        },
    )
    await db.commit()
    await db.refresh(record)
    return AIAnalysisResponse.model_validate(record)


@router.get("/documents/{document_id}/analysis", response_model=AIAnalysisResponse)
async def get_document_analysis(
    document_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> AIAnalysisResponse:
    doc = (await db.execute(select(Document).where(Document.id == document_id))).scalar_one_or_none()
    if doc is None:
        raise NotFoundError("Document not found")
    await get_org_membership(db, doc.organization_id, user)

    record = (
        await db.execute(
            select(AIAnalysisResult)
            .where(AIAnalysisResult.document_id == document_id)
            .order_by(desc(AIAnalysisResult.created_at))
            .limit(1)
        )
    ).scalar_one_or_none()
    if record is None:
        raise NotFoundError("AI analysis not found for this document")
    return AIAnalysisResponse.model_validate(record)
