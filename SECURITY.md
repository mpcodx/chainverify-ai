# Security Policy

## Reporting a Vulnerability

If you discover a security vulnerability in ChainVerify AI, please **do not** open a public GitHub issue.

Instead, report it privately to the repository maintainers via GitHub Security Advisories or private security contact channels with:
- A clear description of the vulnerability and potential impact.
- Step-by-step reproduction instructions.
- Affected components (Backend, Smart Contracts, Frontend, Infrastructure).

## Security Principles

- **Zero PII on Chain**: Only cryptographic salted commitments (`bytes32`) and opaque document ID hashes are written on-chain.
- **No Trust by Wallet Alone**: Organizations must complete administrative KYC/KYB verification independently of wallet authorization.
- **Defense in Depth**: Argon2id password hashing, JWT + refresh token rotation, AES-256-GCM field encryption, magic-byte validation, ClamAV scanning, and tamper-evident chained audit logs.
