"""Authentication, refresh token rotation, reuse detection, and RBAC tests."""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_auth_lifecycle_and_refresh_reuse_detection(client: AsyncClient):
    reg_resp = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "alice@university.edu",
            "full_name": "Alice Smith",
            "password": "StrongPassword!2026",
            "role": "org_admin",
        },
    )
    assert reg_resp.status_code == 201
    data = reg_resp.json()
    access = data["access_token"]
    refresh_1 = data["refresh_token"]
    verify_token = data["dev_verification_token"]
    assert verify_token

    # Verify email
    v_resp = await client.post("/api/v1/auth/verify-email", json={"token": verify_token})
    assert v_resp.status_code == 200
    assert v_resp.json()["is_verified"] is True

    # Rotate refresh token
    r_resp = await client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_1})
    assert r_resp.status_code == 200
    refresh_2 = r_resp.json()["refresh_token"]
    assert refresh_2 != refresh_1

    # Reuse old refresh_1 -> must reject and revoke family
    reuse_resp = await client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_1})
    assert reuse_resp.status_code == 401

    # Now refresh_2 must also be revoked because family was compromised
    revoked_resp = await client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_2})
    assert revoked_resp.status_code == 401

    # Non-super-admin cannot access admin audit logs
    me_headers = {"Authorization": f"Bearer {access}"}
    admin_resp = await client.get("/api/v1/admin/audit-logs", headers=me_headers)
    assert admin_resp.status_code in (401, 403)
