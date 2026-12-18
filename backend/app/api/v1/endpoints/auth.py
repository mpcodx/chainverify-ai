"""Authentication endpoints."""

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.database import get_db
from app.models.auth import User
from app.schemas.auth import (
    ForgotPasswordRequest,
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    ResetPasswordRequest,
    TokenPairResponse,
    UserResponse,
    VerifyEmailRequest,
)
from app.schemas.common import MessageResponse
from app.security.rbac import get_current_user
from app.services.auth_service import (
    login_user,
    logout_session,
    register_user,
    request_password_reset,
    reset_password,
    rotate_refresh_token,
    verify_email_token,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=TokenPairResponse, status_code=201)
async def register(
    body: RegisterRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> TokenPairResponse:
    ip = request.client.host if request.client else None
    user, verify_token = await register_user(
        db=db,
        email=body.email,
        full_name=body.full_name,
        password=body.password,
        role=body.role,
        ip_address=ip,
    )
    tokens = await login_user(
        db=db,
        email=body.email,
        password=body.password,
        ip_address=ip,
        user_agent=request.headers.get("user-agent"),
    )
    settings = get_settings()
    return TokenPairResponse(
        access_token=tokens["access_token"],
        refresh_token=tokens["refresh_token"],
        expires_in_seconds=tokens["expires_in_seconds"],
        user=UserResponse.model_validate(user),
        dev_verification_token=verify_token if settings.app_env != "production" else None,
    )


@router.post("/verify-email", response_model=UserResponse)
async def verify_email(
    body: VerifyEmailRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> UserResponse:
    ip = request.client.host if request.client else None
    user = await verify_email_token(db, body.token, ip_address=ip)
    return UserResponse.model_validate(user)


@router.post("/login", response_model=TokenPairResponse)
async def login(
    body: LoginRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> TokenPairResponse:
    ip = request.client.host if request.client else None
    tokens = await login_user(
        db=db,
        email=body.email,
        password=body.password,
        ip_address=ip,
        user_agent=request.headers.get("user-agent"),
    )
    return TokenPairResponse(
        access_token=tokens["access_token"],
        refresh_token=tokens["refresh_token"],
        expires_in_seconds=tokens["expires_in_seconds"],
        user=UserResponse.model_validate(tokens["user"]),
    )


@router.post("/refresh", response_model=TokenPairResponse)
async def refresh(
    body: RefreshRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> TokenPairResponse:
    ip = request.client.host if request.client else None
    tokens = await rotate_refresh_token(db, body.refresh_token, ip_address=ip)
    return TokenPairResponse(
        access_token=tokens["access_token"],
        refresh_token=tokens["refresh_token"],
        expires_in_seconds=tokens["expires_in_seconds"],
        user=UserResponse.model_validate(tokens["user"]),
    )


@router.post("/logout", response_model=MessageResponse)
async def logout(
    body: RefreshRequest | None = None,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    await logout_session(db, user, body.refresh_token if body else None)
    return MessageResponse(message="Logged out successfully")


@router.post("/forgot-password", response_model=MessageResponse)
async def forgot_password(
    body: ForgotPasswordRequest,
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    await request_password_reset(db, body.email)
    return MessageResponse(
        message="If an account with that email exists, password reset instructions have been sent."
    )


@router.post("/reset-password", response_model=MessageResponse)
async def reset_password_endpoint(
    body: ResetPasswordRequest,
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    await reset_password(db, body.token, body.new_password)
    return MessageResponse(message="Password has been reset successfully")


@router.get("/me", response_model=UserResponse)
async def get_me(user: User = Depends(get_current_user)) -> UserResponse:
    return UserResponse.model_validate(user)
