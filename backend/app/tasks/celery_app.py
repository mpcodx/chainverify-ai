"""Celery application and background tasks for blockchain receipts, events, and email."""

import asyncio

from celery import Celery
from sqlalchemy import select

from app.blockchain.listener import poll_and_store_events
from app.blockchain.service import BlockchainTransactionService
from app.core.config import get_settings
from app.core.database import get_session_factory
from app.models.blockchain import BlockchainTransaction
from app.services.notification_service import send_email_sync

settings = get_settings()

celery_app = Celery(
    "chainverify",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    beat_schedule={
        "sync-pending-blockchain-txs": {
            "task": "app.tasks.celery_app.sync_pending_transactions_task",
            "schedule": 15.0,
        },
        "poll-blockchain-events": {
            "task": "app.tasks.celery_app.poll_blockchain_events_task",
            "schedule": 20.0,
        },
    },
)


@celery_app.task(name="app.tasks.celery_app.send_email_task", bind=True, max_retries=3)
def send_email_task(self, recipient_email: str, subject: str, body: str) -> bool:
    ok = send_email_sync(recipient_email, subject, body)
    if not ok:
        raise self.retry(countdown=30)
    return ok


@celery_app.task(name="app.tasks.celery_app.sync_pending_transactions_task")
def sync_pending_transactions_task() -> int:
    async def _run() -> int:
        factory = get_session_factory()
        svc = BlockchainTransactionService()
        updated = 0
        async with factory() as db:
            res = await db.execute(
                select(BlockchainTransaction).where(
                    BlockchainTransaction.status.in_(["PENDING", "SUBMITTED"])
                )
            )
            for tx in res.scalars().all():
                await svc.sync_pending_transaction(db, tx)
                updated += 1
            await db.commit()
        return updated

    return asyncio.run(_run())


@celery_app.task(name="app.tasks.celery_app.poll_blockchain_events_task")
def poll_blockchain_events_task() -> int:
    async def _run() -> int:
        factory = get_session_factory()
        async with factory() as db:
            count = await poll_and_store_events(db)
            await db.commit()
            return count

    return asyncio.run(_run())
