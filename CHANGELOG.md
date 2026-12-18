# Changelog

All notable changes to ChainVerify AI will be documented in this file.

## [1.0.0] - 2026-12-18

### Added
- Initial enterprise SaaS architecture for ChainVerify AI.
- Solidity `DocumentRegistry.sol` smart contract with RBAC, issuer authorization, revocation, pause controls, and Hardhat test suite.
- FastAPI backend with SQLAlchemy 2.x async models, Alembic migrations, JWT + refresh rotation, Argon2id, RBAC, and organization isolation.
- Cryptographic SHA-256 + 32-byte salt commitment engine and Web3.py transaction/event pipeline.
- Encrypted storage abstraction, ClamAV validation hooks, QR code generation, and public verification engine.
- Modular AI document intelligence (OCR, classification, duplicate detection, advisory tampering analysis).
- Next.js App Router frontend with Public, Organization, User, and Super Admin portals.
- Docker Compose, Nginx reverse proxy, and GitHub Actions CI workflows.
