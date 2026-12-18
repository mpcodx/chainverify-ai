"""Authentication, Session Management, and Refresh Token Rotation Service."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.exceptions import AuthenticationError, AuthorizationError, ConflictError
from app.models.auth import RefreshToken, User, UserSession
from app.security.crypto import (
    create_access_token,
    generate_opaque_token,
    hash_password,
    hash_token,
    validate_password_strength,
    verify_password,
)
from app.services.audit_service import record_audit_event
from app.services.notification_service import queue_notification


async def register_user(
    db: AsyncSession,
    email: str,
    full_name: str,
    password: str,
    role: str = "document_owner",
    ip_address: str | None = None,
) -> tuple[User, str]:
    normalized_email = email.strip().lower()
    existing = await db.execute(select(User).where(User.email == normalized_email))
    if existing.scalar_one_or_none() is not None:
        raise ConflictError("An account with this email already exists", code="EMAIL_EXISTS")

    validate_password_strength(password)
    verify_token = generate_opaque_token(24)
    user = User(
        email=normalized_email,
        full_name=full_name.strip(),
        password_hash=hash_password(password),
        platform_role=role if role in {"document_owner", "org_admin"} else "document_owner",
        is_verified=False,
        email_verification_token_hash=hash_token(verify_token),
    )
    db.add(user)
    await db.flush()

    await queue_notification(
        db,
        recipient_email=user.email,
        notification_type="email_verification",
        subject="Verify your ChainVerify AI email address",
        body=f"Hello {user.full_name},\n\nYour email verification token is: {verify_token}\n",
        user_id=user.id,
    )
    await record_audit_event(
        db,
        action="auth.register",
        resource_type="user",
        resource_id=str(user.id),
        actor_user_id=user.id,
        ip_address=ip_address,
        details={"email": user.email, "role": user.platform_role},
    )
    await db.commit()
    await db.refresh(user)
    return user, verify_token


async def verify_email_token(db: AsyncSession, token: str, ip_address: str | None = None) -> User:
    token_hash = hash_token(token)
    res = await db.execute(select(User).where(User.email_verification_token_hash == token_hash))
    user = res.scalar_one_or_none()
    if user is None:
        raise AuthenticationError("Invalid or expired email verification token")
    user.is_verified = True
    user.email_verification_token_hash = None
    await record_audit_event(
        db,
        action="auth.verify_email",
        resource_type="user",
        resource_id=str(user.id),
        actor_user_id=user.id,
        ip_address=ip_address,
    )
    await db.commit()
    await db.refresh(user)
    return user


async def login_user(
    db: AsyncSession,
    email: str,
    password: str,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> dict:
    settings = get_settings()
    normalized_email = email.strip().lower()
    res = await db.execute(select(User).where(User.email == normalized_email))
    user = res.scalar_one_or_none()
    if user is None or not verify_password(password, user.password_hash):
        await record_audit_event(
            db,
            action="auth.login_failed",
            resource_type="user",
            resource_id=normalized_email,
            ip_address=ip_address,
            severity="warning",
        )
        await db.commit()
        raise AuthenticationError("Invalid email or password")

    if not user.is_active or user.is_suspended:
        raise AuthorizationError("Account is suspended or inactive")

    now = datetime.now(UTC)
    refresh_expires = now + timedelta(days=settings.refresh_token_expire_days)
    session = UserSession(
        user_id=user.id,
        ip_address=ip_address,
        user_agent=user_agent[:512] if user_agent else None,
        expires_at=refresh_expires,
        last_seen_at=now,
    )
    db.add(session)
    await db.flush()

    raw_refresh = generate_opaque_token(32)
    family_id = uuid4()
    db.add(
        RefreshToken(
            user_id=user.id,
            session_id=session.id,
            token_hash=hash_token(raw_refresh),
            family_id=family_id,
            expires_at=refresh_expires,
        )
    )
    user.last_login_at = now
    access_token = create_access_token(
        user_id=user.id,
        email=user.email,
        platform_role=user.platform_role,
        session_id=session.id,
    )
    await record_audit_event(
        db,
        action="auth.login",
        resource_type="user_session",
        resource_id=str(session.id),
        actor_user_id=user.id,
        ip_address=ip_address,
    )
    await db.commit()
    return {
        "access_token": access_token,
        "refresh_token": raw_refresh,
        "expires_in_seconds": settings.access_token_expire_minutes * 60,
        "user": user,
    }


async def rotate_refresh_token(
    db: AsyncSession,
    raw_refresh_token: str,
    ip_address: str | None = None,
) -> dict:
    settings = get_settings()
    token_hash = hash_token(raw_refresh_token)
    res = await db.execute(select(RefreshToken).where(RefreshToken.token_hash == token_hash))
    stored = res.scalar_one_or_none()
    if stored is None:
        raise AuthenticationError("Invalid refresh token")

    if stored.is_revoked:
        # Token reuse detected: revoke entire family and session
        await db.execute(
            update(RefreshToken)
            .where(RefreshToken.family_id == stored.family_id)
            .values(is_revoked=True)
        )
        await db.execute(
            update(UserSession)
            .where(UserSession.id == stored.session_id)
            .values(is_revoked=True)
        )
        await record_audit_event(
            db,
            action="auth.refresh_token_reuse_detected",
            resource_type="refresh_token",
            resource_id=str(stored.family_id),
            actor_user_id=stored.user_id,
            ip_address=ip_address,
            severity="critical",
        )
        await db.commit()
        raise AuthenticationError("Refresh token reuse detected; session revoked")

    exp = (
        stored.expires_at.replace(tzinfo=UTC)
        if stored.expires_at.tzinfo is None
        else stored.expires_at
    )
    if exp < datetime.now(UTC):
        raise AuthenticationError("Refresh token expired")

    user_res = await db.execute(select(User).where(User.id == stored.user_id))
    user = user_res.scalar_one_or_none()
    if user is None or not user.is_active or user.is_suspended:
        raise AuthorizationError("Account unavailable")

    new_raw_refresh = generate_opaque_token(32)
    new_token = RefreshToken(
        user_id=user.id,
        session_id=stored.session_id,
        token_hash=hash_token(new_raw_refresh),
        family_id=stored.family_id,
        expires_at=datetime.now(UTC) + timedelta(days=settings.refresh_token_expire_days),
    )
    db.add(new_token)
    await db.flush()

    stored.is_revoked = True
    stored.replaced_by_token_id = new_token.id

    access_token = create_access_token(
        user_id=user.id,
        email=user.email,
        platform_role=user.platform_role,
        session_id=stored.session_id,
    )
    await db.commit()
    return {
        "access_token": access_token,
        "refresh_token": new_raw_refresh,
        "expires_in_seconds": settings.access_token_expire_minutes * 60,
        "user": user,
    }


async def logout_session(db: AsyncSession, user: User, raw_refresh_token: str | None) -> None:
    if raw_refresh_token:
        token_hash = hash_token(raw_refresh_token)
        res = await db.execute(select(RefreshToken).where(RefreshToken.token_hash == token_hash))
        stored = res.scalar_one_or_none()
        if stored and stored.user_id == user.id:
            await db.execute(
                update(RefreshToken)
                .where(RefreshToken.family_id == stored.family_id)
                .values(is_revoked=True)
            )
            await db.execute(
                update(UserSession)
                .where(UserSession.id == stored.session_id)
                .values(is_revoked=True)
            )
    await record_audit_event(
        db,
        action="auth.logout",
        resource_type="user",
        resource_id=str(user.id),
        actor_user_id=user.id,
    )
    await db.commit()


async def request_password_reset(db: AsyncSession, email: str) -> str | None:
    res = await db.execute(select(User).where(User.email == email.strip().lower()))
    user = res.scalar_one_or_none()
    if user is None:
        return None
    reset_token = generate_opaque_token(24)
    user.password_reset_token_hash = hash_token(reset_token)
    user.password_reset_expires_at = datetime.now(UTC) + timedelta(hours=1)
    await queue_notification(
        db,
        recipient_email=user.email,
        notification_type="password_reset",
        subject="ChainVerify AI Password Reset",
        body=f"Your password reset token (valid 1 hour): {reset_token}",
        user_id=user.id,
    )
    await db.commit()
    return reset_token


async def reset_password(db: AsyncSession, token: str, new_password: str) -> None:
    validate_password_strength(new_password)
    token_hash = hash_token(token)
    res = await db.execute(select(User).where(User.password_reset_token_hash == token_hash))
    user = res.scalar_one_or_none()
    if user is None or user.password_reset_expires_at is None:
        raise AuthenticationError("Invalid or expired password reset token")

    exp = (
        user.password_reset_expires_at.replace(tzinfo=UTC)
        if user.password_reset_expires_at.tzinfo is None
        else user.password_reset_expires_at
    )
    if exp < datetime.now(UTC):
        raise AuthenticationError("Password reset token expired")

    user.password_hash = hash_password(new_password)
    user.password_reset_token_hash = None
    user.password_reset_expires_at = None
    await db.execute(
        update(UserSession).where(UserSession.user_id == user.id).values(is_revoked=True)
    )
    await db.execute(
        update(RefreshToken).where(RefreshToken.user_id == user.id).values(is_revoked=True)
    )
    await record_audit_event(
        db,
        action="auth.password_reset",
        resource_type="user",
        resource_id=str(user.id),
        actor_user_id=user.id,
    )
    await db.commit()
