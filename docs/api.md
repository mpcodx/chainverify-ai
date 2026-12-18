# ChainVerify AI REST API Reference

Base URL: `/api/v1`  
Interactive OpenAPI Docs: `/docs` (Swagger UI) and `/redoc` (ReDoc) when enabled.

## Authentication

Bearer JWT access tokens are required for protected endpoints:
```http
Authorization: Bearer <access_token>
```

Organization API integrations may also authenticate with an `X-API-Key: cv_live_...` header on permitted endpoints.

## Endpoint Groups

### Authentication (`/api/v1/auth`)
- `POST /auth/register` – Register a new user and trigger email verification.
- `POST /auth/verify-email` – Verify email using token.
- `POST /auth/login` – Authenticate and receive access + rotated refresh tokens.
- `POST /auth/refresh` – Rotate refresh token and obtain fresh token pair.
- `POST /auth/logout` – Revoke current session and refresh token family.
- `POST /auth/forgot-password` – Request password reset token.
- `POST /auth/reset-password` – Reset password using token.
- `GET /auth/me` – Retrieve current authenticated user profile and permissions.

### Organizations (`/api/v1/organizations`)
- `POST /organizations` – Register an organization and submit profile details.
- `GET /organizations` – List organizations (filtered by role & pagination).
- `GET /organizations/{id}` – Get organization details.
- `PATCH /organizations/{id}` – Update organization profile.
- `POST /organizations/{id}/verification-documents` – Upload supporting KYB documents.
- `POST /organizations/{id}/approve` – Super Admin approval/rejection (separate from wallet).
- `POST /organizations/{id}/suspend` – Super Admin suspension.
- `POST /organizations/{id}/members` – Invite/add organization staff or admin.
- `GET /organizations/{id}/api-keys` & `POST /organizations/{id}/api-keys` – Manage scoped API keys.

### Documents (`/api/v1/documents`)
- `POST /documents/upload` – Upload single document (PDF/PNG/JPG/JPEG/WebP), validate magic bytes, scan, encrypt, hash.
- `POST /documents/bulk-upload` – Upload multiple documents atomically per file.
- `POST /documents/issue` – Issue document, compute salted SHA-256 commitment, create QR code, submit blockchain tx.
- `GET /documents` – Paginated, filterable, sortable document list.
- `GET /documents/{id}` – Document metadata, commitment, blockchain status, QR payload.
- `GET /documents/{id}/download` – Authorized download stream or presigned URL.
- `GET /documents/{id}/qr` – Download PNG or SVG QR code.
- `POST /documents/{id}/revoke` – Authorized revocation with reason and on-chain transaction.
- `GET /documents/{id}/history` – Version, blockchain, and verification audit history.

### Public Verification (`/api/v1/verify`)
- `POST /verify` – Verify by `document_id` (and optional uploaded file hash).
- `GET /verify/{document_id}` – Public verification check by opaque document ID.
- `POST /verify/upload` – Public verification by document ID + uploaded file comparison.
- `GET /verify/{document_id}/history` – Publicly permitted verification timeline.

### Blockchain, Analytics & AI
- `GET /blockchain/networks`, `GET /blockchain/transactions`, `GET /blockchain/transactions/{hash}`, `GET /blockchain/status`
- `GET /analytics/overview`, `GET /analytics/documents`, `GET /analytics/verifications`, `GET /analytics/blockchain`
- `POST /ai/documents/analyze`, `GET /ai/documents/{id}/analysis`
