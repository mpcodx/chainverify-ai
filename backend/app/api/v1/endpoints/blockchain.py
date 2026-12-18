"""Blockchain network, transaction, status, and event synchronization endpoints."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.blockchain.client import BlockchainClient
from app.blockchain.listener import poll_and_store_events
from app.blockchain.service import BlockchainTransactionService
from app.core.database import get_db
from app.core.exceptions import NotFoundError
from app.models.auth import User
from app.models.blockchain import BlockchainNetwork, BlockchainTransaction
from app.models.organization import OrganizationMember
from app.security.rbac import get_current_user, require_roles

router = APIRouter(prefix="/blockchain", tags=["Blockchain"])


@router.get("/status")
async def blockchain_status() -> dict:
    return BlockchainClient().get_status()


@router.get("/networks")
async def list_networks(db: AsyncSession = Depends(get_db)) -> list[dict]:
    rows = (await db.execute(select(BlockchainNetwork))).scalars().all()
    if not rows:
        status = BlockchainClient().get_status()
        return [
            {
                "name": status.get("network_name"),
                "chain_id": status.get("expected_chain_id"),
                "contract_address": status.get("contract_address"),
                "connected": status.get("connected", False),
                "is_active": status.get("enabled", False),
            }
        ]
    return [
        {
            "id": str(n.id),
            "name": n.name,
            "chain_id": n.chain_id,
            "explorer_base_url": n.explorer_base_url,
            "confirmations_required": n.confirmations_required,
            "is_testnet": n.is_testnet,
            "is_active": n.is_active,
        }
        for n in rows
    ]


@router.get("/transactions")
async def list_transactions(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    status: str | None = None,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    stmt = select(BlockchainTransaction)
    count_stmt = select(func.count(BlockchainTransaction.id))
    if user.platform_role != "super_admin":
        org_ids = select(OrganizationMember.organization_id).where(
            OrganizationMember.user_id == user.id,
            OrganizationMember.is_active.is_(True),
        )
        stmt = stmt.where(BlockchainTransaction.organization_id.in_(org_ids))
        count_stmt = count_stmt.where(BlockchainTransaction.organization_id.in_(org_ids))
    if status:
        stmt = stmt.where(BlockchainTransaction.status == status)
        count_stmt = count_stmt.where(BlockchainTransaction.status == status)

    total = (await db.execute(count_stmt)).scalar_one()
    txs = (
        await db.execute(
            stmt.order_by(desc(BlockchainTransaction.created_at))
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).scalars().all()
    return {
        "items": [
            {
                "id": str(t.id),
                "document_id": str(t.document_id) if t.document_id else None,
                "organization_id": str(t.organization_id) if t.organization_id else None,
                "operation_type": t.operation_type,
                "tx_hash": t.tx_hash,
                "from_address": t.from_address,
                "to_address": t.to_address,
                "block_number": t.block_number,
                "gas_used": t.gas_used,
                "confirmations": t.confirmations,
                "status": t.status,
                "error_message": t.error_message,
                "created_at": t.created_at.isoformat(),
                "confirmed_at": t.confirmed_at.isoformat() if t.confirmed_at else None,
            }
            for t in txs
        ],
        "total": int(total),
        "page": page,
        "page_size": page_size,
    }


@router.get("/transactions/{tx_hash}")
async def get_transaction(
    tx_hash: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    res = await db.execute(
        select(BlockchainTransaction).where(BlockchainTransaction.tx_hash == tx_hash)
    )
    tx = res.scalar_one_or_none()
    if tx is None:
        raise NotFoundError("Blockchain transaction not found")

    if tx.status in {"PENDING", "SUBMITTED"}:
        svc = BlockchainTransactionService()
        await svc.sync_pending_transaction(db, tx)
        await db.commit()

    return {
        "id": str(tx.id),
        "operation_type": tx.operation_type,
        "tx_hash": tx.tx_hash,
        "status": tx.status,
        "block_number": tx.block_number,
        "gas_used": tx.gas_used,
        "confirmations": tx.confirmations,
        "error_message": tx.error_message,
        "created_at": tx.created_at.isoformat(),
        "confirmed_at": tx.confirmed_at.isoformat() if tx.confirmed_at else None,
    }


@router.post("/events/sync")
async def trigger_event_sync(
    _: User = Depends(require_roles("super_admin")),
    db: AsyncSession = Depends(get_db),
) -> dict:
    count = await poll_and_store_events(db)
    await db.commit()
    return {"synced_events": count}
