"""Tamper-evident hash-chained Audit Logging Service."""

import hashlib
import json
from typing import Any
from uuid import UUID

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.analytics import AuditLog

GENESIS_HASH = "0" * 64


def compute_audit_entry_hash(
    sequence_number: int,
    previous_hash: str,
    action: str,
    resource_type: str,
    resource_id: str | None,
    actor_user_id: UUID | None,
    organization_id: UUID | None,
    details_json: dict[str, Any],
) -> str:
    canonical = json.dumps(
        {
            "seq": sequence_number,
            "prev": previous_hash,
            "action": action,
            "resource_type": resource_type,
            "resource_id": resource_id,
            "actor_user_id": str(actor_user_id) if actor_user_id else None,
            "organization_id": str(organization_id) if organization_id else None,
            "details": details_json,
        },
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


async def record_audit_event(
    db: AsyncSession,
    action: str,
    resource_type: str,
    resource_id: str | None = None,
    actor_user_id: UUID | None = None,
    organization_id: UUID | None = None,
    ip_address: str | None = None,
    severity: str = "info",
    details: dict[str, Any] | None = None,
) -> AuditLog:
    res = await db.execute(
        select(AuditLog).order_by(desc(AuditLog.sequence_number)).limit(1)
    )
    last_entry = res.scalar_one_or_none()
    seq = (last_entry.sequence_number + 1) if last_entry else 1
    prev_hash = last_entry.entry_hash if last_entry else GENESIS_HASH
    payload = details or {}

    entry_hash = compute_audit_entry_hash(
        sequence_number=seq,
        previous_hash=prev_hash,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        actor_user_id=actor_user_id,
        organization_id=organization_id,
        details_json=payload,
    )

    log = AuditLog(
        sequence_number=seq,
        actor_user_id=actor_user_id,
        organization_id=organization_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        ip_address=ip_address,
        severity=severity,
        details_json=payload,
        previous_hash=prev_hash,
        entry_hash=entry_hash,
    )
    db.add(log)
    await db.flush()
    return log


async def verify_audit_chain_integrity(db: AsyncSession) -> tuple[bool, int]:
    """Verify every audit log record's hash chain from genesis onward."""
    res = await db.execute(select(AuditLog).order_by(AuditLog.sequence_number.asc()))
    entries = list(res.scalars().all())
    expected_prev = GENESIS_HASH
    for idx, entry in enumerate(entries, start=1):
        if entry.sequence_number != idx or entry.previous_hash != expected_prev:
            return False, idx
        recomputed = compute_audit_entry_hash(
            sequence_number=entry.sequence_number,
            previous_hash=entry.previous_hash,
            action=entry.action,
            resource_type=entry.resource_type,
            resource_id=entry.resource_id,
            actor_user_id=entry.actor_user_id,
            organization_id=entry.organization_id,
            details_json=entry.details_json,
        )
        if recomputed != entry.entry_hash:
            return False, idx
        expected_prev = entry.entry_hash
    return True, len(entries)
