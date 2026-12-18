# ChainVerify AI Architecture

## Overview

ChainVerify AI follows a clean layered architecture separating HTTP transport, application services, persistence repositories, cryptographic hashing, EVM blockchain integration, encrypted storage, and advisory AI processing.

## Component Architecture

```mermaid
flowchart TB
    User[Public / User / Org / Admin Browsers] --> Nginx[Nginx Reverse Proxy]
    Nginx --> Frontend[Next.js App Router Frontend]
    Nginx --> Backend[FastAPI Backend API v1]
    Backend --> Auth[Auth & RBAC Service]
    Backend --> OrgSvc[Organization Service]
    Backend --> DocSvc[Document & Hashing Service]
    Backend --> VerSvc[Verification & QR Service]
    Backend --> AISvc[AI Document Intelligence Service]
    Backend --> AuditSvc[Tamper-Evident Audit Service]
    Backend --> DB[(PostgreSQL 16)]
    Backend --> Redis[(Redis)]
    Backend --> Storage[(Encrypted S3 / Local Storage)]
    Backend --> Web3[Web3.py Integration Service]
    Redis --> Celery[Celery Workers & Beat]
    Celery --> Web3
    Celery --> AISvc
    Celery --> Mail[SMTP / Email Delivery]
    Web3 --> EVM[EVM RPC - Anvil / Sepolia]
    EVM --> Contract[DocumentRegistry.sol]
    Listener[Blockchain Event Listener] --> EVM
    Listener --> DB
```

## Key Design Principles

1. **Zero On-Chain PII**: Smart contracts store only `keccak256(publicDocumentId)`, salted `bytes32` commitments, issuer address, issuance timestamp, and revocation state.
2. **Defense-in-Depth Verification**: Public verification never trusts database rows alone; it validates document existence, issuer authorization at issuance time, on-chain commitment equality, optional uploaded file SHA-256 + salt commitment, non-revocation, and required block confirmations.
3. **Multi-Tenant Organization Isolation**: Every organization-scoped query and repository enforces `organization_id` boundaries and RBAC permissions on the backend.
4. **Tamper-Evident Audit Chain**: Each audit log record computes `entry_hash = SHA256(previous_hash || canonical_payload)` to detect retrospective tampering.
