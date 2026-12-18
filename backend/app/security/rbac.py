"""Role-Based Access Control (RBAC) and authentication dependencies."""

from collections.abc import Callable
from datetime import UTC, datetime
from uuid import UUID

from fastapi import Depends, Header, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.exceptions import AuthenticationError, AuthorizationError
from app.models.auth import User, UserSession
from app.models.organization import ApiKey, Organization, OrganizationMember
from app.security.crypto import decode_access_token, hash_token

bearer_scheme = HTTPBearer(auto_error=False)

ROLE_PERMISSIONS: dict[str, set[str]] = {
    "super_admin": {
        "platform:manage",
        "organizations:approve",
        "organizations:suspend",
        "organizations:read_all",
        "users:manage",
        "documents:read_all",
        "blockchain:manage",
        "audit:read",
        "analytics:platform",
    },
    "org_admin": {
        "organization:manage",
        "organization:members:manage",
        "organization:api_keys:manage",
        "organization:templates:manage",
        "documents:upload",
        "documents:issue",
        "documents:revoke",
        "documents:read_org",
        "documents:verify",
        "analytics:org",
        "ai:analyze",
    },
    "org_staff": {
        "documents:upload",
        "documents:issue",
        "documents:read_org",
        "documents:verify",
        "ai:analyze",
    },
    "document_owner": {
        "documents:read_own",
        "documents:share_own",
        "documents:verify",
    },
}


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    if credentials is None or not credentials.credentials:
        raise AuthenticationError("Missing bearer authorization token")

    payload = decode_access_token(credentials.credentials)
    user_id_str = payload.get("sub")
    session_id_str = payload.get("sid")
    if not user_id_str or not session_id_str:
        raise AuthenticationError("Invalid token claims")

    user_id = UUID(user_id_str)
    session_id = UUID(session_id_str)

    user_res = await db.execute(select(User).where(User.id == user_id))
    user = user_res.scalar_one_or_none()
    if user is None:
        raise AuthenticationError("User not found")
    if not user.is_active or user.is_suspended:
        raise AuthorizationError("Account is inactive or suspended")

    sess_res = await db.execute(select(UserSession).where(UserSession.id == session_id))
    session = sess_res.scalar_one_or_none()
    if session is None or session.is_revoked:
        raise AuthenticationError("Session has been revoked", code="SESSION_REVOKED")
    expires_at = (
        session.expires_at.replace(tzinfo=UTC)
        if session.expires_at.tzinfo is None
        else session.expires_at
    )
    if expires_at < datetime.now(UTC):
        raise AuthenticationError("Session expired", code="SESSION_EXPIRED")

    return user


async def get_optional_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> User | None:
    if credentials is None or not credentials.credentials:
        return None
    return await get_current_user(credentials=credentials, db=db)


def require_roles(*allowed_roles: str) -> Callable:
    async def _role_checker(user: User = Depends(get_current_user)) -> User:
        if user.platform_role not in allowed_roles:
            raise AuthorizationError(
                f"Role '{user.platform_role}' is not permitted to perform this action"
            )
        return user

    return _role_checker


async def get_org_membership(
    db: AsyncSession,
    organization_id: UUID,
    user: User,
    require_admin: bool = False,
    require_issue: bool = False,
    require_revoke: bool = False,
) -> OrganizationMember | None:
    """Validate organization boundary and member permissions."""
    if user.platform_role == "super_admin":
        return None

    res = await db.execute(
        select(OrganizationMember).where(
            OrganizationMember.organization_id == organization_id,
            OrganizationMember.user_id == user.id,
            OrganizationMember.is_active.is_(True),
        )
    )
    member = res.scalar_one_or_none()
    if member is None:
        raise AuthorizationError("You do not belong to this organization")
    if require_admin and member.role_name != "org_admin":
        raise AuthorizationError("Organization admin privileges required")
    if require_issue and not member.can_issue_documents and member.role_name != "org_admin":
        raise AuthorizationError("Document issuance permission required")
    if require_revoke and not member.can_revoke_documents and member.role_name != "org_admin":
        raise AuthorizationError("Document revocation permission required")
    return member


async def authenticate_api_key(
    request: Request,
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
    db: AsyncSession = Depends(get_db),
) -> Organization | None:
    if not x_api_key:
        return None
    key_hash = hash_token(x_api_key)
    res = await db.execute(
        select(ApiKey).where(ApiKey.key_hash == key_hash, ApiKey.is_active.is_(True))
    )
    api_key = res.scalar_one_or_none()
    if api_key is None:
        raise AuthenticationError("Invalid API key")
    if api_key.expires_at:
        exp = (
            api_key.expires_at.replace(tzinfo=UTC)
            if api_key.expires_at.tzinfo is None
            else api_key.expires_at
        )
        if exp < datetime.now(UTC):
            raise AuthenticationError("API key expired")

    org_res = await db.execute(select(Organization).where(Organization.id == api_key.organization_id))
    org = org_res.scalar_one_or_none()
    if org is None or org.is_suspended:
        raise AuthorizationError("Organization is suspended or unavailable")

    api_key.last_used_at = datetime.now(UTC)
    await db.commit()
    request.state.api_key_scopes = [s.strip() for s in api_key.scopes.split(",") if s.strip()]
    return org
