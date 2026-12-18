# ChainVerify AI Security Architecture

## 1. Identity & Authentication
- Passwords hashed with **Argon2id** (`argon2-cffi`) enforcing minimum length and complexity rules.
- Short-lived JWT access tokens (`15m` default) paired with **rotating opaque refresh tokens** whose SHA-256 digests are persisted in `refresh_tokens`. Reuse of a rotated token revokes the token family.
- Session tracking in `user_sessions` supporting explicit revocation.

## 2. Cryptographic Document Fingerprinting
1. Raw file bytes are hashed with `SHA-256` (`document_digest`, 32 bytes).
2. A CSPRNG 32-byte salt (`os.urandom(32)`) is generated per issued commitment.
3. Domain-separated commitment:
   `commitment = SHA-256(b"CHAINVERIFY_V1:" + document_digest + salt)`
4. The salt is encrypted at rest using **AES-256-GCM** (`APP_ENCRYPTION_KEY`) before database storage.
5. Only `commitment` and `keccak256(public_document_id)` are written to `DocumentRegistry.sol`.
6. Verification uses `hmac.compare_digest` for constant-time digest/commitment comparison.

## 3. File Upload Hardening
- Strict extension & MIME allowlist (`application/pdf`, `image/png`, `image/jpeg`, `image/webp`).
- **Magic-byte inspection** verifying file signatures regardless of client `Content-Type`.
- Filename sanitization stripping path traversal sequences and control characters.
- Configurable size limit (`MAX_UPLOAD_SIZE_MB`) and optional **ClamAV** daemon streaming scan.
- Private S3 server-side encryption (SSE-S3 / SSE-KMS) or private encrypted local storage with authorized downloads only.

## 4. Tamper-Evident Audit Logging
Every security-relevant action records an immutable row in `audit_logs` linked to `previous_hash` via SHA-256 chaining, verifiable via integrity check utilities.
