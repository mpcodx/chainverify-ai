"""Module H: Public Verification Endpoints (No account required)."""

from fastapi import APIRouter, Depends, File, Form, Request, UploadFile
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.analytics import VerificationLog
from app.schemas.document import VerificationResponse, VerifyRequest
from app.services.qr_service import validate_public_document_id
from app.services.verification_service import verify_document_public

router = APIRouter(prefix="/verify", tags=["Public Verification"])


@router.post("", response_model=VerificationResponse)
async def verify_post(
    body: VerifyRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> VerificationResponse:
    return await verify_document_public(
        db=db,
        public_document_id=body.document_id,
        uploaded_sha256=body.file_sha256,
        method="id_lookup",
        requester_ip=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )


@router.get("/{document_id}", response_model=VerificationResponse)
async def verify_get(
    document_id: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> VerificationResponse:
    return await verify_document_public(
        db=db,
        public_document_id=document_id,
        method="qr",
        requester_ip=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )


@router.post("/upload", response_model=VerificationResponse)
async def verify_with_file(
    request: Request,
    document_id: str = Form(...),
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
) -> VerificationResponse:
    data = await file.read()
    return await verify_document_public(
        db=db,
        public_document_id=document_id,
        uploaded_bytes=data,
        method="file_upload",
        requester_ip=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )


@router.get("/{document_id}/history")
async def get_public_verification_history(
    document_id: str,
    db: AsyncSession = Depends(get_db),
) -> list[dict]:
    cleaned = validate_public_document_id(document_id)
    rows = (
        await db.execute(
            select(VerificationLog)
            .where(VerificationLog.public_document_id == cleaned)
            .order_by(desc(VerificationLog.created_at))
            .limit(25)
        )
    ).scalars().all()
    return [
        {
            "method": r.verification_method,
            "result_status": r.result_status,
            "blockchain_confirmed": r.blockchain_confirmed,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]
