"""Organization management, KYB verification, members, templates, and API keys."""

from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.exceptions import NotFoundError
from app.models.auth import User
from app.models.document import DocumentTemplate
from app.models.organization import ApiKey, Organization, OrganizationMember
from app.schemas.common import PaginatedResponse
from app.schemas.document import DocumentTemplateCreateRequest
from app.schemas.organization import (
    ApiKeyCreateRequest,
    ApiKeyResponse,
    OrganizationApprovalRequest,
    OrganizationCreateRequest,
    OrganizationMemberInviteRequest,
    OrganizationMemberResponse,
    OrganizationResponse,
    OrganizationSuspendRequest,
    OrganizationUpdateRequest,
)
from app.security.rbac import get_current_user, get_org_membership, require_roles
from app.services.org_service import (
    add_organization_member,
    approve_organization,
    create_api_key,
    create_organization,
    suspend_organization,
    upload_kyb_document,
)

router = APIRouter(prefix="/organizations", tags=["Organizations"])


@router.post("", response_model=OrganizationResponse, status_code=201)
async def create_org(
    body: OrganizationCreateRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> OrganizationResponse:
    org = await create_organization(
        db=db,
        creator=user,
        name=body.name,
        organization_type=body.organization_type,
        registration_number=body.registration_number,
        country=body.country,
        website_url=body.website_url,
        contact_email=body.contact_email,
        description=body.description,
        issuer_wallet_address=body.issuer_wallet_address,
    )
    return OrganizationResponse.model_validate(org)


@router.get("", response_model=PaginatedResponse[OrganizationResponse])
async def list_organizations(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    status: str | None = None,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PaginatedResponse[OrganizationResponse]:
    stmt = select(Organization)
    count_stmt = select(func.count(Organization.id))
    if user.platform_role != "super_admin":
        member_org_ids = select(OrganizationMember.organization_id).where(
            OrganizationMember.user_id == user.id,
            OrganizationMember.is_active.is_(True),
        )
        stmt = stmt.where(Organization.id.in_(member_org_ids))
        count_stmt = count_stmt.where(Organization.id.in_(member_org_ids))

    if status:
        stmt = stmt.where(Organization.verification_status == status)
        count_stmt = count_stmt.where(Organization.verification_status == status)

    total = (await db.execute(count_stmt)).scalar_one()
    rows = (
        await db.execute(
            stmt.order_by(Organization.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).scalars().all()
    return PaginatedResponse(
        items=[OrganizationResponse.model_validate(o) for o in rows],
        total=int(total),
        page=page,
        page_size=page_size,
    )


@router.get("/{org_id}", response_model=OrganizationResponse)
async def get_organization(
    org_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> OrganizationResponse:
    await get_org_membership(db, org_id, user)
    res = await db.execute(select(Organization).where(Organization.id == org_id))
    org = res.scalar_one_or_none()
    if org is None:
        raise NotFoundError("Organization not found")
    return OrganizationResponse.model_validate(org)


@router.patch("/{org_id}", response_model=OrganizationResponse)
async def update_organization(
    org_id: UUID,
    body: OrganizationUpdateRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> OrganizationResponse:
    await get_org_membership(db, org_id, user, require_admin=True)
    res = await db.execute(select(Organization).where(Organization.id == org_id))
    org = res.scalar_one_or_none()
    if org is None:
        raise NotFoundError("Organization not found")

    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(org, field, value)
    await db.commit()
    await db.refresh(org)
    return OrganizationResponse.model_validate(org)


@router.post("/{org_id}/verification-documents", status_code=201)
async def upload_org_kyb_doc(
    org_id: UUID,
    document_type: str = Form(default="incorporation_certificate"),
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    data = await file.read()
    doc = await upload_kyb_document(
        db=db,
        org_id=org_id,
        actor=user,
        document_type=document_type,
        filename=file.filename or "kyb.pdf",
        data=data,
    )
    return {
        "id": str(doc.id),
        "organization_id": str(doc.organization_id),
        "document_type": doc.document_type,
        "sha256_digest": doc.sha256_digest,
        "review_status": doc.review_status,
    }


@router.post("/{org_id}/approve", response_model=OrganizationResponse)
async def approve_org_endpoint(
    org_id: UUID,
    body: OrganizationApprovalRequest,
    admin_user: User = Depends(require_roles("super_admin")),
    db: AsyncSession = Depends(get_db),
) -> OrganizationResponse:
    org = await approve_organization(
        db=db,
        org_id=org_id,
        admin_user=admin_user,
        approved=body.approved,
        notes=body.notes,
        authorize_on_chain=body.authorize_on_chain,
    )
    return OrganizationResponse.model_validate(org)


@router.post("/{org_id}/suspend", response_model=OrganizationResponse)
async def suspend_org_endpoint(
    org_id: UUID,
    body: OrganizationSuspendRequest,
    admin_user: User = Depends(require_roles("super_admin")),
    db: AsyncSession = Depends(get_db),
) -> OrganizationResponse:
    org = await suspend_organization(
        db=db,
        org_id=org_id,
        admin_user=admin_user,
        suspended=body.suspended,
        reason=body.reason,
    )
    return OrganizationResponse.model_validate(org)


@router.post("/{org_id}/members", response_model=OrganizationMemberResponse, status_code=201)
async def add_member_endpoint(
    org_id: UUID,
    body: OrganizationMemberInviteRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> OrganizationMemberResponse:
    member = await add_organization_member(
        db=db,
        org_id=org_id,
        actor=user,
        email=body.email,
        full_name=body.full_name,
        role_name=body.role_name,
        can_issue_documents=body.can_issue_documents,
        can_revoke_documents=body.can_revoke_documents,
    )
    return OrganizationMemberResponse.model_validate(member)


@router.get("/{org_id}/members", response_model=list[OrganizationMemberResponse])
async def list_members_endpoint(
    org_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[OrganizationMemberResponse]:
    await get_org_membership(db, org_id, user)
    res = await db.execute(
        select(OrganizationMember).where(OrganizationMember.organization_id == org_id)
    )
    return [OrganizationMemberResponse.model_validate(m) for m in res.scalars().all()]


@router.post("/{org_id}/api-keys", response_model=ApiKeyResponse, status_code=201)
async def create_api_key_endpoint(
    org_id: UUID,
    body: ApiKeyCreateRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ApiKeyResponse:
    key, raw_secret = await create_api_key(db, org_id, user, body.name, body.scopes)
    resp = ApiKeyResponse.model_validate(key)
    resp.plaintext_key = raw_secret
    return resp


@router.get("/{org_id}/api-keys", response_model=list[ApiKeyResponse])
async def list_api_keys_endpoint(
    org_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[ApiKeyResponse]:
    await get_org_membership(db, org_id, user, require_admin=True)
    res = await db.execute(select(ApiKey).where(ApiKey.organization_id == org_id))
    return [ApiKeyResponse.model_validate(k) for k in res.scalars().all()]


@router.post("/{org_id}/templates", status_code=201)
async def create_template_endpoint(
    org_id: UUID,
    body: DocumentTemplateCreateRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    await get_org_membership(db, org_id, user, require_admin=True)
    tpl = DocumentTemplate(
        organization_id=org_id,
        name=body.name,
        description=body.description,
        layout_config=body.layout_config,
        qr_placement=body.qr_placement,
    )
    db.add(tpl)
    await db.commit()
    await db.refresh(tpl)
    return {"id": str(tpl.id), "name": tpl.name, "qr_placement": tpl.qr_placement}


@router.get("/{org_id}/templates")
async def list_templates_endpoint(
    org_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[dict]:
    await get_org_membership(db, org_id, user)
    res = await db.execute(
        select(DocumentTemplate).where(DocumentTemplate.organization_id == org_id)
    )
    return [
        {
            "id": str(t.id),
            "name": t.name,
            "description": t.description,
            "qr_placement": t.qr_placement,
            "is_active": t.is_active,
        }
        for t in res.scalars().all()
    ]
