"""Super Admin & Audit endpoints."""

from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.exceptions import NotFoundError
from app.models.analytics import AuditLog, Notification
from app.models.auth import User
from app.schemas.auth import UserResponse
from app.security.rbac import get_current_user, require_roles
from app.services.audit_service import record_audit_event, verify_audit_chain_integrity

router = APIRouter(prefix="/admin", tags=["Admin & Audit"])


@router.get("/audit-logs")
async def list_audit_logs(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    severity: str | None = None,
    _: User = Depends(require_roles("super_admin")),
    db: AsyncSession = Depends(get_db),
) -> dict:
    stmt = select(AuditLog)
    count_stmt = select(func.count(AuditLog.id))
    if severity:
        stmt = stmt.where(AuditLog.severity == severity)
        count_stmt = count_stmt.where(AuditLog.severity == severity)

    total = (await db.execute(count_stmt)).scalar_one()
    rows = (
        await db.execute(
            stmt.order_by(desc(AuditLog.sequence_number))
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).scalars().all()
    return {
        "items": [
            {
                "id": str(r.id),
                "sequence_number": r.sequence_number,
                "actor_user_id": str(r.actor_user_id) if r.actor_user_id else None,
                "organization_id": str(r.organization_id) if r.organization_id else None,
                "action": r.action,
                "resource_type": r.resource_type,
                "resource_id": r.resource_id,
                "severity": r.severity,
                "details": r.details_json,
                "previous_hash": r.previous_hash,
                "entry_hash": r.entry_hash,
                "created_at": r.created_at.isoformat(),
            }
            for r in rows
        ],
        "total": int(total),
        "page": page,
        "page_size": page_size,
    }


@router.get("/audit-logs/verify")
async def verify_audit_integrity(
    _: User = Depends(require_roles("super_admin")),
    db: AsyncSession = Depends(get_db),
) -> dict:
    valid, checked = await verify_audit_chain_integrity(db)
    return {"chain_valid": valid, "entries_checked": checked}


@router.get("/users")
async def list_users(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    _: User = Depends(require_roles("super_admin")),
    db: AsyncSession = Depends(get_db),
) -> dict:
    total = (await db.execute(select(func.count(User.id)))).scalar_one()
    users = (
        await db.execute(
            select(User)
            .order_by(desc(User.created_at))
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).scalars().all()
    return {
        "items": [UserResponse.model_validate(u) for u in users],
        "total": int(total),
        "page": page,
        "page_size": page_size,
    }


@router.patch("/users/{user_id}/suspend")
async def toggle_user_suspension(
    user_id: UUID,
    suspended: bool,
    admin_user: User = Depends(require_roles("super_admin")),
    db: AsyncSession = Depends(get_db),
) -> UserResponse:
    user = (await db.execute(select(User).where(User.id == user_id))).scalar_one_or_none()
    if user is None:
        raise NotFoundError("User not found")
    user.is_suspended = suspended
    await record_audit_event(
        db,
        action="admin.user_suspended" if suspended else "admin.user_unsuspended",
        resource_type="user",
        resource_id=str(user.id),
        actor_user_id=admin_user.id,
        severity="warning",
    )
    await db.commit()
    await db.refresh(user)
    return UserResponse.model_validate(user)


@router.get("/notifications")
async def list_my_notifications(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[dict]:
    rows = (
        await db.execute(
            select(Notification)
            .where(Notification.user_id == user.id)
            .order_by(desc(Notification.created_at))
            .limit(30)
        )
    ).scalars().all()
    return [
        {
            "id": str(n.id),
            "notification_type": n.notification_type,
            "subject": n.subject,
            "delivery_status": n.delivery_status,
            "is_read": n.is_read,
            "created_at": n.created_at.isoformat(),
        }
        for n in rows
    ]
