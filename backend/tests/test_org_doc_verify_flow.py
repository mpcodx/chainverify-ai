"""End-to-end backend tests: Organization KYB, Issuance, Verification, Revocation, AI & Audit."""

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.blockchain.client import OnChainVerificationResult
from app.core.config import get_settings
from app.models.auth import User


def _make_sample_pdf(text: str = "Bachelor of Science Degree Certificate") -> bytes:
    # Minimal valid PDF with readable text stream for PyMuPDF
    stream = f"BT /F1 12 Tf 72 720 Td ({text} CERT-2026-9911) Tj ET"
    return (
        b"%PDF-1.4\n"
        b"1 0 obj<< /Type /Catalog /Pages 2 0 R >>endobj\n"
        b"2 0 obj<< /Type /Pages /Kids [3 0 R] /Count 1 >>endobj\n"
        b"3 0 obj<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>endobj\n"
        + f"4 0 obj<< /Length {len(stream)} >>stream\n{stream}\nendstream\nendobj\n".encode()
        + b"5 0 obj<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>endobj\n"
        b"xref\n0 6\n0000000000 65535 f \n"
        b"trailer<< /Size 6 /Root 1 0 R >>\nstartxref\n0\n%%EOF\n"
    )


@pytest.mark.asyncio
async def test_full_organization_document_verification_and_isolation(
    client: AsyncClient, db_session: AsyncSession, monkeypatch
):
    # 1. Register org admin and an outsider user
    org_reg = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "registrar@mit-demo.edu",
            "full_name": "Org Registrar",
            "password": "StrongPassword!2026",
            "role": "org_admin",
        },
    )
    assert org_reg.status_code == 201
    org_headers = {"Authorization": f"Bearer {org_reg.json()['access_token']}"}

    outsider_reg = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "outsider@other.edu",
            "full_name": "Outsider User",
            "password": "StrongPassword!2026",
            "role": "org_admin",
        },
    )
    assert outsider_reg.status_code == 201
    outsider_headers = {"Authorization": f"Bearer {outsider_reg.json()['access_token']}"}

    # Promote a super admin directly in DB for approval flow
    admin_reg = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "super@chainverify.io",
            "full_name": "Platform Admin",
            "password": "StrongPassword!2026",
            "role": "document_owner",
        },
    )
    assert admin_reg.status_code == 201
    admin_user = (
        await db_session.execute(select(User).where(User.email == "super@chainverify.io"))
    ).scalar_one()
    admin_user.platform_role = "super_admin"
    await db_session.commit()
    admin_login = await client.post(
        "/api/v1/auth/login",
        json={"email": "super@chainverify.io", "password": "StrongPassword!2026"},
    )
    admin_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}

    # 2. Create Organization (pending KYB)
    org_resp = await client.post(
        "/api/v1/organizations",
        headers=org_headers,
        json={
            "name": "Apex Institute of Technology",
            "organization_type": "educational_institution",
            "country": "US",
            "contact_email": "verify@apex.edu",
            "issuer_wallet_address": "0x70997970C51812dc3A010C7d01b50e0d17dc79C8",
        },
    )
    assert org_resp.status_code == 201
    org_id = org_resp.json()["id"]
    assert org_resp.json()["verification_status"] == "pending"

    # 3. Upload document to pending org -> allowed, but issuing BEFORE approval must fail!
    pdf_bytes = _make_sample_pdf()
    up_resp = await client.post(
        "/api/v1/documents/upload",
        headers=org_headers,
        data={
            "organization_id": org_id,
            "title": "B.Sc. Computer Science",
            "document_type": "degree_certificate",
            "owner_email": "grad@student.edu",
            "certificate_number": "CERT-2026-9911",
        },
        files={"file": ("degree.pdf", pdf_bytes, "application/pdf")},
    )
    assert up_resp.status_code == 201
    doc_id = up_resp.json()["id"]
    public_doc_id = up_resp.json()["public_document_id"]

    # Outsider cannot read organization's document
    iso_resp = await client.get(f"/api/v1/documents/{doc_id}", headers=outsider_headers)
    assert iso_resp.status_code == 403

    # Unapproved org cannot issue
    unapproved_issue = await client.post(
        "/api/v1/documents/issue",
        headers=org_headers,
        json={"document_id": doc_id},
    )
    assert unapproved_issue.status_code == 403

    # 4. Super Admin approves org
    app_resp = await client.post(
        f"/api/v1/organizations/{org_id}/approve",
        headers=admin_headers,
        json={"approved": True, "notes": "KYB verified", "authorize_on_chain": False},
    )
    assert app_resp.status_code == 200
    assert app_resp.json()["verification_status"] == "approved"

    # 5. Issue document (with blockchain_enabled=false -> pending_chain, never fakes VERIFIED)
    issue_resp = await client.post(
        "/api/v1/documents/issue",
        headers=org_headers,
        json={"document_id": doc_id},
    )
    assert issue_resp.status_code == 200
    assert issue_resp.json()["commitment_hex"].startswith("0x")
    assert issue_resp.json()["status"] == "pending_chain"

    # Public verification while blockchain disabled returns UNAVAILABLE (never fake VERIFIED)
    ver_offline = await client.get(f"/api/v1/verify/{public_doc_id}")
    assert ver_offline.status_code == 200
    assert ver_offline.json()["status"] == "UNAVAILABLE"

    # 6. Enable blockchain read check against simulated RPC verification response
    monkeypatch.setenv("BLOCKCHAIN_ENABLED", "true")
    get_settings.cache_clear()
    monkeypatch.setattr(
        "app.blockchain.client.BlockchainClient.verify_document_on_chain",
        lambda self, dk, cm: OnChainVerificationResult(
            valid=True,
            exists=True,
            revoked=False,
            issuer="0x70997970C51812dc3A010C7d01b50e0d17dc79C8",
            issued_at=1766000000,
            revoked_at=0,
            issuer_currently_authorized=True,
            current_block=100,
        ),
    )

    ver_ok = await client.post(
        "/api/v1/verify/upload",
        data={"document_id": public_doc_id},
        files={"file": ("degree.pdf", pdf_bytes, "application/pdf")},
    )
    assert ver_ok.status_code == 200
    assert ver_ok.json()["status"] == "VERIFIED"
    assert ver_ok.json()["file_hash_matched"] is True

    # Modified file upload must return MODIFIED
    ver_mod = await client.post(
        "/api/v1/verify/upload",
        data={"document_id": public_doc_id},
        files={"file": ("degree.pdf", pdf_bytes + b"tamper", "application/pdf")},
    )
    assert ver_mod.status_code == 200
    assert ver_mod.json()["status"] == "MODIFIED"
    assert ver_mod.json()["file_hash_matched"] is False

    # 7. QR generation (PNG & SVG)
    qr_png = await client.get(f"/api/v1/documents/{doc_id}/qr?fmt=png", headers=org_headers)
    assert qr_png.status_code == 200
    assert qr_png.content[:8] == b"\x89PNG\r\n\x1a\n"

    qr_svg = await client.get(f"/api/v1/documents/{doc_id}/qr?fmt=svg", headers=org_headers)
    assert qr_svg.status_code == 200
    assert b"<svg" in qr_svg.content

    # 8. AI Document Intelligence (advisory)
    ai_resp = await client.post(
        "/api/v1/ai/documents/analyze",
        headers=org_headers,
        json={"document_id": doc_id},
    )
    assert ai_resp.status_code == 201
    assert ai_resp.json()["is_advisory_only"] is True
    assert ai_resp.json()["predicted_category"] == "degree_certificate"

    # 9. Revoke document -> status becomes REVOKED
    monkeypatch.setenv("BLOCKCHAIN_ENABLED", "false")
    get_settings.cache_clear()
    rev_resp = await client.post(
        f"/api/v1/documents/{doc_id}/revoke",
        headers=org_headers,
        json={"reason": "Student requested reissue with corrected spelling"},
    )
    assert rev_resp.status_code == 200
    assert rev_resp.json()["status"] == "revoked"

    ver_rev = await client.get(f"/api/v1/verify/{public_doc_id}")
    assert ver_rev.status_code == 200
    assert ver_rev.json()["status"] == "REVOKED"

    # 10. Tamper-evident audit chain integrity verification
    audit_verify = await client.get("/api/v1/admin/audit-logs/verify", headers=admin_headers)
    assert audit_verify.status_code == 200
    assert audit_verify.json()["chain_valid"] is True
    assert audit_verify.json()["entries_checked"] >= 5
