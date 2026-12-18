"""Analytics endpoints for Organization and Super Admin dashboards."""

from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.exceptions import AuthorizationError
from app.models.auth import User
from app.security.rbac import get_current_user, get_org_membership
from app.services.analytics_service import (
    get_blockchain_analytics,
    get_document_analytics,
    get_overview_analytics,
    get_verification_analytics,
)

router = APIRouter(prefix="/analytics", tags=["Analytics"])


async def _resolve_org_scope(
    db: AsyncSession, user: User, organization_id: UUID | None
) -> UUID | None:
    if user.platform_role == "super_admin":
        return organization_id
    if organization_id is None:
        raise AuthorizationError("organization_id is required for non-admin analytics queries")
    await get_org_membership(db, organization_id, user)
    return organization_id


@router.get("/overview")
async def analytics_overview(
    organization_id: UUID | None = None,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    scoped_org = await _resolve_org_scope(db, user, organization_id)
    return await get_overview_analytics(db, organization_id=scoped_org)


@router.get("/documents")
async def analytics_documents(
    organization_id: UUID | None = None,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    scoped_org = await _resolve_org_scope(db, user, organization_id)
    return await get_document_analytics(db, organization_id=scoped_org)


@router.get("/verifications")
async def analytics_verifications(
    organization_id: UUID | None = None,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    scoped_org = await _resolve_org_scope(db, user, organization_id)
    return await get_verification_analytics(db, organization_id=scoped_org)


@router.get("/blockchain")
async def analytics_blockchain(
    organization_id: UUID | None = None,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    scoped_org = await _resolve_org_scope(db, user, organization_id)
    return await get_blockchain_analytics(db, organization_id=scoped_org)
