"""Analytics Service computing real database and blockchain metrics."""

from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.blockchain.client import BlockchainClient
from app.models.analytics import AuditLog, VerificationLog
from app.models.auth import User
from app.models.blockchain import BlockchainTransaction
from app.models.document import Document
from app.models.organization import Organization


async def get_overview_analytics(
    db: AsyncSession,
    organization_id: UUID | None = None,
) -> dict:
    doc_filter = [Document.deleted_at.is_(None)]
    tx_filter = []
    if organization_id is not None:
        doc_filter.append(Document.organization_id == organization_id)
        tx_filter.append(BlockchainTransaction.organization_id == organization_id)

    total_docs = (
        await db.execute(select(func.count(Document.id)).where(*doc_filter))
    ).scalar_one()
    issued_docs = (
        await db.execute(
            select(func.count(Document.id)).where(*doc_filter, Document.status == "issued")
        )
    ).scalar_one()
    revoked_docs = (
        await db.execute(
            select(func.count(Document.id)).where(*doc_filter, Document.status == "revoked")
        )
    ).scalar_one()
    pending_txs = (
        await db.execute(
            select(func.count(BlockchainTransaction.id)).where(
                *tx_filter, BlockchainTransaction.status.in_(["CREATED", "PENDING", "SUBMITTED"])
            )
        )
    ).scalar_one()
    failed_txs = (
        await db.execute(
            select(func.count(BlockchainTransaction.id)).where(
                *tx_filter, BlockchainTransaction.status == "FAILED"
            )
        )
    ).scalar_one()
    total_txs = (
        await db.execute(select(func.count(BlockchainTransaction.id)).where(*tx_filter))
    ).scalar_one()

    ver_query = select(func.count(VerificationLog.id))
    ver_success_query = select(func.count(VerificationLog.id)).where(
        VerificationLog.result_status == "VERIFIED"
    )
    if organization_id is not None:
        ver_query = ver_query.join(Document, VerificationLog.document_id == Document.id).where(
            Document.organization_id == organization_id
        )
        ver_success_query = ver_success_query.join(
            Document, VerificationLog.document_id == Document.id
        ).where(Document.organization_id == organization_id)

    total_verifications = (await db.execute(ver_query)).scalar_one()
    verified_verifications = (await db.execute(ver_success_query)).scalar_one()
    success_rate = (
        round((verified_verifications / total_verifications) * 100.0, 2)
        if total_verifications > 0
        else 0.0
    )

    payload: dict = {
        "total_documents": int(total_docs),
        "issued_documents": int(issued_docs),
        "revoked_documents": int(revoked_docs),
        "pending_transactions": int(pending_txs),
        "failed_transactions": int(failed_txs),
        "total_transactions": int(total_txs),
        "total_verifications": int(total_verifications),
        "verified_verifications": int(verified_verifications),
        "verification_success_rate": success_rate,
    }

    if organization_id is None:
        total_orgs = (await db.execute(select(func.count(Organization.id)))).scalar_one()
        active_orgs = (
            await db.execute(
                select(func.count(Organization.id)).where(
                    Organization.verification_status == "approved",
                    Organization.is_suspended.is_(False),
                )
            )
        ).scalar_one()
        total_users = (await db.execute(select(func.count(User.id)))).scalar_one()
        security_alerts = (
            await db.execute(
                select(func.count(AuditLog.id)).where(
                    AuditLog.severity.in_(["warning", "critical"])
                )
            )
        ).scalar_one()
        payload.update(
            {
                "total_organizations": int(total_orgs),
                "active_organizations": int(active_orgs),
                "total_users": int(total_users),
                "security_alerts": int(security_alerts),
                "network_status": BlockchainClient().get_status(),
            }
        )

    return payload


async def get_document_analytics(
    db: AsyncSession, organization_id: UUID | None = None
) -> dict:
    stmt = select(Document.created_at, Document.status, Document.document_type).where(
        Document.deleted_at.is_(None)
    )
    if organization_id is not None:
        stmt = stmt.where(Document.organization_id == organization_id)
    rows = (await db.execute(stmt)).all()

    by_month: dict[str, int] = {}
    by_status: dict[str, int] = {}
    by_type: dict[str, int] = {}
    for created_at, status, doc_type in rows:
        month_key = created_at.strftime("%Y-%m")
        by_month[month_key] = by_month.get(month_key, 0) + 1
        by_status[status] = by_status.get(status, 0) + 1
        by_type[doc_type] = by_type.get(doc_type, 0) + 1

    monthly_series = [{"month": k, "count": by_month[k]} for k in sorted(by_month.keys())]
    return {
        "monthly_issuance": monthly_series,
        "by_status": by_status,
        "by_type": by_type,
    }


async def get_verification_analytics(
    db: AsyncSession, organization_id: UUID | None = None
) -> dict:
    stmt = select(VerificationLog.result_status, VerificationLog.verification_method)
    if organization_id is not None:
        stmt = stmt.join(Document, VerificationLog.document_id == Document.id).where(
            Document.organization_id == organization_id
        )
    rows = (await db.execute(stmt)).all()
    by_result: dict[str, int] = {}
    by_method: dict[str, int] = {}
    for res_status, method in rows:
        by_result[res_status] = by_result.get(res_status, 0) + 1
        by_method[method] = by_method.get(method, 0) + 1
    return {"by_result": by_result, "by_method": by_method}


async def get_blockchain_analytics(
    db: AsyncSession, organization_id: UUID | None = None
) -> dict:
    stmt = select(BlockchainTransaction.status, BlockchainTransaction.operation_type)
    if organization_id is not None:
        stmt = stmt.where(BlockchainTransaction.organization_id == organization_id)
    rows = (await db.execute(stmt)).all()
    by_status: dict[str, int] = {}
    by_operation: dict[str, int] = {}
    for status, op in rows:
        by_status[status] = by_status.get(status, 0) + 1
        by_operation[op] = by_operation.get(op, 0) + 1
    return {
        "by_status": by_status,
        "by_operation": by_operation,
        "network_status": BlockchainClient().get_status(),
    }
