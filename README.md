# ChainVerify AI

**Trust Every Document. Verify on Blockchain.**

![Status](https://img.shields.io/badge/status-active%20development-blue)
![Python](https://img.shields.io/badge/python-3.12%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115%2B-009688?logo=fastapi&logoColor=white)
![Next.js](https://img.shields.io/badge/Next.js-15-000000?logo=nextdotjs&logoColor=white)
![Solidity](https://img.shields.io/badge/Solidity-0.8.24-363636?logo=solidity&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-green)

ChainVerify AI is an enterprise SaaS platform for blockchain-anchored digital identity and document verification. It enables universities, educational institutions, employers, and government-authorized issuers to issue, manage, revoke, and publicly verify tamper-evident digital certificates using salted SHA-256 commitments and Ethereum smart contracts.

**Repository:** `https://github.com/<your-username>/chainverify-ai` *(update with your published GitHub URL)*

---

## 2. Project Overview

### What Problem It Solves
Credential forgery and slow manual verification cost institutions and employers significant time and trust. Traditional PDFs or centralized databases can be altered or compromised without independent proof of issuance.

### Why Blockchain & Cryptographic Commitments
- **Public Verifiability**: Commitments anchored in `DocumentRegistry.sol` provide independent, immutable timestamps and issuer attribution.
- **Zero On-Chain PII**: Original files, recipient names, and metadata are **never** written to a public blockchain. Only `keccak256(public_document_id)` and a salted SHA-256 commitment (`bytes32`) are stored on-chain.
- **Decoupled Trust**: Wallet ownership alone never grants trust. Organizations must complete off-chain KYB approval by a Super Admin before issuance or on-chain authorization.

### Who Uses ChainVerify AI
- **Super Admins**: Review institutional KYB applications, monitor EVM networks, inspect hash-chained audit logs, and manage platform security.
- **Organization Admins & Staff**: Upload documents, issue salted commitments, generate QR codes, manage staff/API keys, run advisory AI analysis, and revoke compromised credentials.
- **Document Owners**: View issued credentials, copy verification links, download QR codes, and manage sharing policies.
- **Public Visitors**: Verify any credential by ID, QR link, or original file upload without creating an account.

---

## 3. Key Features

### Implemented
- [x] **Authentication & RBAC**: Argon2id password hashing, JWT access tokens, rotating refresh tokens with reuse detection, session tracking, and backend RBAC (`super_admin`, `org_admin`, `org_staff`, `document_owner`).
- [x] **Organization KYB Management**: Separate organization registration, KYB document uploads, Super Admin approval/suspension, staff management, and scoped API keys.
- [x] **Hardened Document Management**: Single & bulk upload (PDF, PNG, JPG, JPEG, WebP), magic-byte inspection, filename sanitization, optional ClamAV scanning, encrypted storage (local AES-256-GCM or private S3 SSE).
- [x] **Salted SHA-256 Commitment Engine**: Deterministic `SHA-256("CHAINVERIFY_V1:" || digest || 32-byte CSPRNG salt)` with AES-256-GCM encrypted salt storage and constant-time comparison.
- [x] **Solidity Smart Contract (`DocumentRegistry.sol`)**: OpenZeppelin `AccessControl`, `Pausable`, `ReentrancyGuard`, issuer authorization/revocation, document registration/revocation, and verification.
- [x] **Web3.py Transaction & Event Pipeline**: Chain-ID verification, gas estimation, idempotent tx state machine (`CREATED` -> `PENDING` -> `SUBMITTED` -> `CONFIRMED` / `FAILED`), receipt tracking, and event synchronization.
- [x] **QR Code Generation**: PNG and SVG QR codes encoding opaque verification URLs (`/verify/CV-YYYY-XXXXXXXX`).
- [x] **Public Verification Portal**: Evaluates `VERIFIED`, `INVALID`, `MODIFIED`, `REVOKED`, `PENDING`, `NOT_FOUND`, and `UNAVAILABLE` (distinguishing RPC outages from invalid documents; never returns `VERIFIED` from DB alone).
- [x] **Document Revocation**: Permanent on-chain/off-chain revocation records preserving original issuance history and notifying owners.
- [x] **Tamper-Evident Audit Logging**: Sequentially SHA-256 hash-chained audit logs with integrity verification endpoint.
- [x] **Advisory AI Document Intelligence**: Local PyMuPDF/Tesseract OCR text extraction, category classification, duplicate detection, and metadata anomaly heuristics (strictly advisory).
- [x] **Next.js Frontend Portals**: Public site + Verification page, Organization Portal, Document Owner Portal, and Super Admin Portal with Recharts analytics.
- [x] **DevOps & CI**: Dockerfiles, Docker Compose, Nginx reverse proxy, and GitHub Actions workflows.

### Planned / Production Hardening Extensions
- [ ] **AWS KMS EIP-1559 Signing**: KMS adapter stub is in place; requires production `AWS_KMS_KEY_ID` integration and live KMS verification.
- [ ] **TOTP MFA Enrollment UI**: Database columns (`mfa_enabled`, `mfa_secret_encrypted`) are present; interactive TOTP QR enrollment endpoints/UI are planned.
- [ ] **Playwright E2E Suite**: Planned for full browser workflow automation against a live Docker stack.

---

## 4. Architecture

```mermaid
flowchart TB
    Frontend[Next.js App Router Frontend] --> Backend[FastAPI Backend API v1]
    Backend --> DocSvc[Document Processing & Encrypted S3/Local Storage]
    Backend --> HashSvc[SHA-256 & Salted Commitment Service]
    Backend --> AISvc[AI Document Intelligence - PyMuPDF / Tesseract]
    Backend --> DB[(PostgreSQL 16)]
    Backend --> Redis[(Redis)]
    Redis --> Celery[Celery Workers & Beat]
    Celery --> Web3[Web3.py Integration Service]
    Backend --> Web3
    Web3 --> Contract[Ethereum DocumentRegistry.sol]
    Listener[Blockchain Event Listener] --> Contract
    Listener --> DB
```

---

## 5. Technology Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | Next.js 15 (App Router), React 19, TypeScript (strict), Tailwind CSS, Lucide Icons, React Hook Form, Zod, TanStack Query, Recharts |
| **Backend** | Python 3.12+, FastAPI, Pydantic v2, SQLAlchemy 2.x (async), Alembic, PostgreSQL 16, Redis 7, Celery, WebSockets |
| **Blockchain** | Solidity 0.8.24, OpenZeppelin Contracts 5.x, Hardhat, Web3.py 7+/8, `eth-account`, Local Hardhat/Anvil & Ethereum Sepolia |
| **Security & Storage** | Argon2id (`argon2-cffi`), PyJWT, AES-256-GCM (`cryptography`), AWS S3 SSE / AES-256-GCM local storage, ClamAV `INSTREAM` |
| **AI / OCR** | PyMuPDF (`pymupdf`), Pillow, `pytesseract` (optional Tesseract OCR binary) |
| **DevOps** | Docker, Docker Compose, Nginx, GitHub Actions |

---

## 6. Project Structure

```text
chainverify-ai/
├── backend/
│   ├── app/
│   │   ├── ai/                  # OCR, classification, duplicate & tampering heuristics
│   │   ├── api/v1/endpoints/    # Auth, Orgs, Documents, Verify, Blockchain, Analytics, AI, Admin
│   │   ├── blockchain/          # Web3.py client, ABI, tx manager, event listener
│   │   ├── core/                # Config, async SQLAlchemy DB, logging, exceptions
│   │   ├── models/              # 24 SQLAlchemy 2.x tables
│   │   ├── schemas/             # Pydantic request/response schemas
│   │   ├── security/            # Argon2, JWT, AES-256-GCM, SHA-256 commitments, magic-byte checks, RBAC
│   │   ├── services/            # Auth, Org, Document, Storage, QR, Verification, Audit, Notification, Analytics
│   │   ├── tasks/               # Celery worker & beat tasks
│   │   └── main.py              # FastAPI application & WebSocket endpoint
│   ├── migrations/              # Alembic configuration and initial migration
│   ├── tests/                   # Pytest unit and integration suite
│   ├── Dockerfile
│   └── requirements.txt
├── contracts/
│   ├── contracts/DocumentRegistry.sol
│   ├── scripts/deploy.ts
│   ├── test/DocumentRegistry.test.ts
│   └── hardhat.config.ts
├── frontend/
│   ├── src/
│   │   ├── app/                 # Public, /verify, /org, /portal, /admin App Router pages
│   │   ├── components/          # Navbar, PortalShell, VerificationChecker, StatusBadge, Toasts
│   │   ├── hooks/               # Auth context
│   │   ├── services/            # Typed REST API client
│   │   └── types/               # Strict TypeScript domain models
│   └── Dockerfile
├── infrastructure/
│   └── nginx/nginx.conf
├── docs/                        # architecture.md, api.md, security.md, blockchain.md, deployment.md
├── scripts/                     # seed_admin.py
├── .github/workflows/           # backend-tests.yml, frontend-checks.yml, contract-tests.yml
├── docker-compose.yml
├── .env.example
└── LICENSE
```

---

## 7. Prerequisites

- Python `3.12+` (`uv` or `venv` + `pip`)
- Node.js `22+` and `npm`
- PostgreSQL `16` and Redis `7` (or Docker + Docker Compose)
- Git
- Optional: `tesseract-ocr` and `clamav` daemon for full image OCR and malware scanning

---

## 8. Installation

### Option A: Local Development Setup

```bash
# 1. Clone the repository
git clone https://github.com/<your-username>/chainverify-ai.git
cd chainverify-ai

# 2. Configure environment variables
cp .env.example .env
# Edit .env with strong random JWT_SECRET_KEY and APP_ENCRYPTION_KEY

# 3. Compile & test smart contracts
cd contracts
npm install
npx hardhat test
cd ..

# 4. Set up Python backend
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

In a new terminal, start the frontend:

```bash
cd frontend
npm install
npm run dev
```

### Option B: Docker Compose Stack

```bash
cp .env.example .env
docker compose up -d --build
docker compose exec backend alembic upgrade head
```

---

## 9. Environment Variables

See [`.env.example`](.env.example) for the complete annotated template. Key variables include:

| Variable | Purpose | Example |
| :--- | :--- | :--- |
| `JWT_SECRET_KEY` | JWT signing key (min 32 chars) | `replace-with-secure-random-jwt-secret` |
| `APP_ENCRYPTION_KEY` | 32-byte base64 key for AES-256-GCM salt encryption | `base64-32-byte-key` |
| `DATABASE_URL` | Async PostgreSQL connection URI | `postgresql+asyncpg://user:pass@localhost:5432/chainverify` |
| `REDIS_URL` | Redis URL for rate limiting & Celery | `redis://localhost:6379/0` |
| `STORAGE_BACKEND` | `local` (encrypted at rest) or `s3` | `local` |
| `BLOCKCHAIN_ENABLED` | Enable live EVM RPC reads/writes | `true` |
| `BLOCKCHAIN_RPC_URL` | Anvil/Hardhat or Sepolia JSON-RPC URL | `http://127.0.0.1:8545` |
| `BLOCKCHAIN_CHAIN_ID` | Expected chain ID (`31337` local, `11155111` Sepolia) | `31337` |
| `DOCUMENT_REGISTRY_ADDRESS` | Deployed `DocumentRegistry.sol` address | `0x0000...` |
| `SIGNER_STRATEGY` | `local_key` (dev/testnet) or `kms` (prod) | `local_key` |
| `NEXT_PUBLIC_API_BASE_URL` | Frontend API base URL | `http://localhost:8000/api/v1` |

Never commit `.env`, real RPC secrets, or wallet private keys.

---

## 10. Smart Contract Deployment

```bash
# Terminal 1: start local EVM node
cd contracts
npx hardhat node

# Terminal 2: deploy DocumentRegistry.sol and export ABI
npx hardhat run scripts/deploy.ts --network localhost
```

For Ethereum Sepolia testnet, configure `SEPOLIA_RPC_URL` and `SEPOLIA_DEPLOYER_PRIVATE_KEY` in `.env`, then run:

```bash
npx hardhat run scripts/deploy.ts --network sepolia
```

Update `DOCUMENT_REGISTRY_ADDRESS`, `BLOCKCHAIN_RPC_URL`, and `BLOCKCHAIN_CHAIN_ID=11155111` in `.env`.

---

## 11. API Documentation

- **Base URL**: `http://localhost:8000/api/v1`
- **Swagger UI**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`

Example public verification request:

```bash
curl -s http://localhost:8000/api/v1/verify/CV-2026-A1B2C3D4 | jq
```

---

## 12. Document Verification Workflow

1. **Organization Registration & KYB**: Institution registers and uploads KYB evidence; Super Admin approves independently of wallet control.
2. **Document Upload**: Backend validates magic bytes, scans (when ClamAV enabled), encrypts, and computes SHA-256.
3. **Salted Commitment**: CSPRNG 32-byte salt produces `SHA-256("CHAINVERIFY_V1:" || digest || salt)`. Salt is encrypted with AES-256-GCM.
4. **Blockchain Anchoring**: `DocumentRegistry.registerDocument(documentKey, commitment)` writes the opaque commitment on-chain.
5. **QR Generation**: PNG/SVG QR codes encode `https://your-domain/verify/<public_document_id>`.
6. **Public Verification**: Checks existence, issuer authorization, on-chain commitment, confirmations, optional uploaded file digest, and revocation status.
7. **Revocation**: Authorized issuer records an immutable `DocumentRevoked` event without erasing original issuance proof.

---

## 13. Screenshots and Demo

> *Screenshots will be added once UI environments are captured.*

- `[Placeholder: Landing & Public Verification Portal]`
- `[Placeholder: Organization Issuance & Analytics Dashboard]`
- `[Placeholder: Super Admin KYB & Audit Chain Console]`

---

## 14. Testing

```bash
# Smart contract tests (Hardhat)
cd contracts && npx hardhat test

# Backend tests & linter (Pytest + Ruff)
cd backend && .venv/bin/ruff check app tests && .venv/bin/pytest -v

# Frontend typecheck, unit tests, and build
cd frontend && npm run typecheck && npm test && npm run build
```

---

## 15. Deployment

See [`docs/deployment.md`](docs/deployment.md) for Docker Compose, Nginx reverse proxy, managed PostgreSQL/Redis, private S3 SSE-KMS, and AWS KMS production guidelines.

---

## 16. Security

See [`SECURITY.md`](SECURITY.md) and [`docs/security.md`](docs/security.md) for password hashing, refresh token reuse detection, AES-256-GCM salt encryption, magic-byte validation, and hash-chained audit logs.

---

## 17. Roadmap

- [x] Authentication & RBAC
- [x] Organization KYB management
- [x] Document upload & salted SHA-256 commitments
- [x] Solidity `DocumentRegistry.sol` & Web3.py integration
- [x] QR code generation & public verification portal
- [x] Document revocation & audit chain
- [x] Advisory AI OCR & tampering heuristics
- [x] Organization, User & Super Admin analytics dashboards
- [ ] Managed production AWS KMS signing & Playwright E2E suite

---

## 18. Contributing

See [`CONTRIBUTING.md`](CONTRIBUTING.md) and [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md).

---

## 19. License

Licensed under the [MIT License](LICENSE).

---

## 20. Author & Credits

Maintained by the ChainVerify AI contributors Manpreet Singh  https://github.com/mpcodx

GitHub: https://github.com/mpcodx
