"""Encrypted object storage service supporting private S3 (with SSE) and local encrypted storage."""

import os
from pathlib import Path
from uuid import uuid4

from app.core.config import get_settings
from app.core.exceptions import NotFoundError
from app.security.crypto import decrypt_bytes, encrypt_bytes


class StorageService:
    """Stores private documents encrypted at rest and retrieves them securely."""

    def __init__(self) -> None:
        self.settings = get_settings()

    def _local_path(self, key: str) -> Path:
        base = Path(self.settings.local_storage_path).resolve()
        base.mkdir(parents=True, exist_ok=True)
        target = (base / key).resolve()
        if not str(target).startswith(str(base)):
            raise ValueError("Invalid storage key path traversal detected")
        target.parent.mkdir(parents=True, exist_ok=True)
        return target

    def put_object(self, prefix: str, filename: str, content: bytes, content_type: str) -> str:
        key = f"{prefix.strip('/')}/{uuid4().hex}_{filename}"
        if self.settings.storage_backend == "s3":
            import boto3

            client = boto3.client(
                "s3",
                endpoint_url=self.settings.s3_endpoint_url,
                region_name=self.settings.s3_region,
                aws_access_key_id=self.settings.s3_access_key_id,
                aws_secret_access_key=self.settings.s3_secret_access_key,
            )
            extra: dict = {"ContentType": content_type}
            if self.settings.s3_use_sse:
                extra["ServerSideEncryption"] = "AES256"
            client.put_object(
                Bucket=self.settings.s3_bucket_name,
                Key=key,
                Body=content,
                **extra,
            )
            return key

        # Local backend: encrypt document bytes at rest using AES-256-GCM
        encrypted_payload = encrypt_bytes(content).encode("ascii")
        path = self._local_path(key)
        path.write_bytes(encrypted_payload)
        os.chmod(path, 0o600)
        return key

    def get_object(self, key: str) -> bytes:
        if self.settings.storage_backend == "s3":
            import boto3

            client = boto3.client(
                "s3",
                endpoint_url=self.settings.s3_endpoint_url,
                region_name=self.settings.s3_region,
                aws_access_key_id=self.settings.s3_access_key_id,
                aws_secret_access_key=self.settings.s3_secret_access_key,
            )
            try:
                response = client.get_object(Bucket=self.settings.s3_bucket_name, Key=key)
                return response["Body"].read()
            except Exception as exc:
                raise NotFoundError("Stored document object not found") from exc

        path = self._local_path(key)
        if not path.exists():
            raise NotFoundError("Stored document object not found")
        raw = path.read_bytes().decode("ascii")
        return decrypt_bytes(raw)

    def generate_presigned_url(self, key: str, expires_in: int = 300) -> str | None:
        if self.settings.storage_backend != "s3":
            return None
        import boto3

        client = boto3.client(
            "s3",
            endpoint_url=self.settings.s3_endpoint_url,
            region_name=self.settings.s3_region,
            aws_access_key_id=self.settings.s3_access_key_id,
            aws_secret_access_key=self.settings.s3_secret_access_key,
        )
        return client.generate_presigned_url(
            "get_object",
            Params={"Bucket": self.settings.s3_bucket_name, "Key": key},
            ExpiresIn=expires_in,
        )
