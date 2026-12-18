"""Smart contract event listener synchronizing DocumentRegistry events into PostgreSQL."""

import logging

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.blockchain.client import BlockchainClient
from app.models.blockchain import BlockchainEvent

logger = logging.getLogger(__name__)


async def poll_and_store_events(
    db: AsyncSession,
    client: BlockchainClient | None = None,
) -> int:
    bc = client or BlockchainClient()
    status = bc.get_status()
    if not status.get("enabled") or not status.get("connected"):
        return 0

    last_res = await db.execute(
        select(BlockchainEvent).order_by(desc(BlockchainEvent.block_number)).limit(1)
    )
    last_ev = last_res.scalar_one_or_none()
    from_block = (last_ev.block_number + 1) if last_ev else 0
    latest_block = int(status.get("block_number") or 0)
    if from_block > latest_block:
        return 0

    events = bc.fetch_contract_events(from_block=from_block, to_block=latest_block)
    inserted = 0
    for ev in events:
        tx_hash = ev["tx_hash"] if ev["tx_hash"].startswith("0x") else f"0x{ev['tx_hash']}"
        existing = await db.execute(
            select(BlockchainEvent).where(
                BlockchainEvent.tx_hash == tx_hash,
                BlockchainEvent.log_index == ev["log_index"],
            )
        )
        if existing.scalar_one_or_none() is not None:
            continue
        db.add(
            BlockchainEvent(
                contract_address=ev["contract_address"],
                tx_hash=tx_hash,
                log_index=ev["log_index"],
                block_number=ev["block_number"],
                event_name=ev["event_name"],
                args_json=ev["args"],
                processed=True,
            )
        )
        inserted += 1
    await db.flush()
    return inserted
