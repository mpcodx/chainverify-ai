"""Application configuration via Pydantic Settings."""

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file="../.env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # Application
    app_name: str = "ChainVerify AI"
    app_env: Literal["development", "testing", "staging", "production"] = "development"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"
    public_verification_base_url: str = "http://localhost:3000/verify"
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    # Security & Auth
    jwt_secret_key: str = Field(
        default="dev-only-change-before-production-32chars-minimum",
        min_length=32,
    )
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 7
    app_encryption_key: str = ""
    password_min_length: int = 12
    rate_limit_requests_per_minute: int = 120

    # Database
    database_url: str = "postgresql+asyncpg://chainverify_user:chainverify_pass@localhost:5432/chainverify"
    database_sync_url: str = "postgresql+psycopg://chainverify_user:chainverify_pass@localhost:5432/chainverify"

    # Redis & Celery
    redis_url: str = "redis://localhost:6379/0"
    celery_broker_url: str = "redis://localhost:6379/1"
    celery_result_backend: str = "redis://localhost:6379/2"

    # Object Storage
    storage_backend: Literal["local", "s3"] = "local"
    local_storage_path: str = "./local_storage"
    s3_endpoint_url: str | None = None
    s3_region: str = "us-east-1"
    s3_bucket_name: str = "chainverify-documents"
    s3_access_key_id: str | None = None
    s3_secret_access_key: str | None = None
    s3_use_sse: bool = True
    max_upload_size_mb: int = 25

    # Malware scanning
    clamav_enabled: bool = False
    clamav_host: str = "localhost"
    clamav_port: int = 3310

    # Blockchain
    blockchain_enabled: bool = False
    blockchain_rpc_url: str = "http://127.0.0.1:8545"
    blockchain_chain_id: int = 31337
    blockchain_network_name: str = "local-anvil"
    blockchain_confirmations_required: int = 1
    document_registry_address: str = "0x0000000000000000000000000000000000000000"
    signer_strategy: Literal["local_key", "kms"] = "local_key"
    blockchain_signer_private_key: str | None = None
    aws_kms_key_id: str | None = None
    gas_price_multiplier: float = 1.15
    tx_receipt_timeout_seconds: int = 120
    tx_max_retries: int = 3

    # Email
    email_backend: Literal["console", "smtp"] = "console"
    smtp_host: str = "localhost"
    smtp_port: int = 587
    smtp_username: str | None = None
    smtp_password: str | None = None
    smtp_from_email: str = "noreply@chainverify.local"
    smtp_use_tls: bool = True

    # AI
    ai_ocr_engine: str = "auto"
    ai_external_provider_consent_required: bool = True
    ai_duplicate_similarity_threshold: float = 0.85

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def max_upload_size_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    return Settings()
