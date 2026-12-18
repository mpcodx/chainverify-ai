"""Organization Management, KYB Approval, Members, and API Key Service."""

import re
import secrets
from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.blockchain.client import BlockchainClient
from app.core.config import get_settings
from app.core.exceptions import ConflictError, NotFoundError, ValidationError
from app.models.auth import User
from app.models.organization import (
    ApiKey,
    Organization,
    OrganizationMember,
    OrganizationVerificationDocument,
)
from app.security.crypto import generate_opaque_token, hash_password, hash_token
from app.security.file_validation import validate_uploaded_file
from app.security.hashing import compute_sha256_hex
from app.security.rbac import get_org_membership
from app.services.audit_service import record_audit_event
from app.services.notification_service import queue_notification
from app.services.storage_service import StorageService


def _slugify(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return f"{slug[:80]}-{secrets.token_hex(3)}"


async def create_organization(
    db: AsyncSession,
    creator: User,
    name: str,
    organization_type: str,
    registration_number: str | None,
    country: str,
    website_url: str | None,
    contact_email: str,
    description: str | None,
    issuer_wallet_address: str | None,
) -> Organization:
    org = Organization(
        name=name.strip(),
        slug=_slugify(name),
        organization_type=organization_type,
        registration_number=registration_number,
        country=country,
        website_url=website_url,
        contact_email=contact_email.lower(),
        description=description,
        issuer_wallet_address=issuer_wallet_address,
        verification_status="pending",
        blockchain_authorized=False,
    )
    db.add(org)
    await db.flush()

    db.add(
        OrganizationMember(
            organization_id=org.id,
            user_id=creator.id,
            role_name="org_admin",
            can_issue_documents=True,
            can_revoke_documents=True,
        )
    )
    if creator.platform_role == "document_owner":
        creator.platform_role = "org_admin"

    await record_audit_event(
        db,
        action="organization.created",
        resource_type="organization",
        resource_id=str(org.id),
        actor_user_id=creator.id,
        organization_id=org.id,
        details={"name": org.name, "status": org.verification_status},
    )
    await db.commit()
    await db.refresh(org)
    return org


async def upload_kyb_document(
    db: AsyncSession,
    org_id: UUID,
    actor: User,
    document_type: str,
    filename: str,
    data: bytes,
) -> OrganizationVerificationDocument:
    await get_org_membership(db, org_id, actor, require_admin=True)
    validated = validate_uploaded_file(filename, data)
    storage = StorageService()
    key = storage.put_object(
        prefix=f"kyb/{org_id}",
        filename=validated.sanitized_filename,
        content=data,
        content_type=validated.detected_mime_type,
    )
    doc = OrganizationVerificationDocument(
        organization_id=org_id,
        uploaded_by_user_id=actor.id,
        document_type=document_type,
        original_filename=validated.sanitized_filename,
        storage_key=key,
        mime_type=validated.detected_mime_type,
        file_size_bytes=validated.file_size_bytes,
        sha256_digest=compute_sha256_hex(data),
        review_status="pending",
    )
    db.add(doc)

    org_res = await db.execute(select(Organization).where(Organization.id == org_id))
    org = org_res.scalar_one_or_none()
    if org and org.verification_status == "pending":
        org.verification_status = "under_review"

    await record_audit_event(
        db,
        action="organization.kyb_uploaded",
        resource_type="organization_verification_document",
        resource_id=str(doc.id),
        actor_user_id=actor.id,
        organization_id=org_id,
    )
    await db.commit()
    await db.refresh(doc)
    return doc


async def approve_organization(
    db: AsyncSession,
    org_id: UUID,
    admin_user: User,
    approved: bool,
    notes: str | None = None,
    authorize_on_chain: bool = False,
) -> Organization:
    res = await db.execute(select(Organization).where(Organization.id == org_id))
    org = res.scalar_one_or_none()
    if org is None:
        raise NotFoundError("Organization not found")

    org.verification_status = "approved" if approved else "rejected"
    org.verification_notes = notes
    org.approved_by_user_id = admin_user.id
    org.approved_at = datetime.now(UTC)

    # Separate KYB approval from blockchain authorization; wallet alone never grants trust
    if approved and authorize_on_chain:
        if not org.issuer_wallet_address:
            raise ValidationError("Organization must set an issuer_wallet_address before on-chain authorization")
        settings = get_settings()
        if settings.blockchain_enabled:
            bc = BlockchainClient()
            bc.authorize_issuer(org.issuer_wallet_address, str(org.id))
            org.blockchain_authorized = True

    await queue_notification(
        db,
        recipient_email=org.contact_email,
        notification_type="organization_approval",
        subject=f"ChainVerify AI Organization {org.verification_status.title()}",
        body=f"Organization '{org.name}' has been marked '{org.verification_status}'. Notes: {notes or 'None'}",
        organization_id=org.id,
    )
    await record_audit_event(
        db,
        action="organization.approval_updated",
        resource_type="organization",
        resource_id=str(org.id),
        actor_user_id=admin_user.id,
        organization_id=org.id,
        details={"approved": approved, "authorize_on_chain": authorize_on_chain},
    )
    await db.commit()
    await db.refresh(org)
    return org


async def suspend_organization(
    db: AsyncSession,
    org_id: UUID,
    admin_user: User,
    suspended: bool,
    reason: str,
) -> Organization:
    res = await db.execute(select(Organization).where(Organization.id == org_id))
    org = res.scalar_one_or_none()
    if org is None:
        raise NotFoundError("Organization not found")

    org.is_suspended = suspended
    org.verification_status = "suspended" if suspended else "approved"
    org.verification_notes = reason
    await record_audit_event(
        db,
        action="organization.suspended" if suspended else "organization.unsuspended",
        resource_type="organization",
        resource_id=str(org.id),
        actor_user_id=admin_user.id,
        organization_id=org.id,
        severity="warning",
        details={"reason": reason},
    )
    await db.commit()
    await db.refresh(org)
    return org


async def add_organization_member(
    db: AsyncSession,
    org_id: UUID,
    actor: User,
    email: str,
    full_name: str,
    role_name: str,
    can_issue_documents: bool,
    can_revoke_documents: bool,
) -> OrganizationMember:
    await get_org_membership(db, org_id, actor, require_admin=True)
    normalized_email = email.strip().lower()
    user_res = await db.execute(select(User).where(User.email == normalized_email))
    user = user_res.scalar_one_or_none()
    if user is None:
        temp_password = f"Cv!{uuid4().hex[:16]}9A"
        user = User(
            email=normalized_email,
            full_name=full_name.strip(),
            password_hash=hash_password(temp_password),
            platform_role=role_name,
            is_verified=False,
        )
        db.add(user)
        await db.flush()

    existing_member = await db.execute(
        select(OrganizationMember).where(
            OrganizationMember.organization_id == org_id,
            OrganizationMember.user_id == user.id,
        )
    )
    if existing_member.scalar_one_or_none() is not None:
        raise ConflictError("User is already a member of this organization")

    member = OrganizationMember(
        organization_id=org_id,
        user_id=user.id,
        role_name=role_name,
        can_issue_documents=can_issue_documents,
        can_revoke_documents=can_revoke_documents,
    )
    db.add(member)
    await record_audit_event(
        db,
        action="organization.member_added",
        resource_type="organization_member",
        resource_id=str(user.id),
        actor_user_id=actor.id,
        organization_id=org_id,
        details={"role_name": role_name, "email": normalized_email},
    )
    await db.commit()
    await db.refresh(member)
    return member


async def create_api_key(
    db: AsyncSession,
    org_id: UUID,
    actor: User,
    name: str,
    scopes: str,
) -> tuple[ApiKey, str]:
    await get_org_membership(db, org_id, actor, require_admin=True)
    raw_secret = f"cv_live_{generate_opaque_token(24)}"
    prefix = raw_secret[:16]
    key = ApiKey(
        organization_id=org_id,
        created_by_user_id=actor.id,
        name=name.strip(),
        key_prefix=prefix,
        key_hash=hash_token(raw_secret),
        scopes=scopes,
    )
    db.add(key)
    await record_audit_event(
        db,
        action="organization.api_key_created",
        resource_type="api_key",
        resource_id=prefix,
        actor_user_id=actor.id,
        organization_id=org_id,
        details={"name": name, "scopes": scopes},
    )
    await db.commit()
    await db.refresh(key)
    return key, raw_secret
