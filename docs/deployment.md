# ChainVerify AI Deployment Guide

## Environments
- **Local Development**: Docker Compose (`postgres`, `redis`, `backend`, `celery-worker`, `celery-beat`, `frontend`, `nginx`, optional `anvil`/`minio`).
- **Staging / Testnet**: Managed PostgreSQL, Redis, S3 bucket with SSE, Ethereum Sepolia RPC, AWS KMS signer.
- **Production**: Multi-AZ RDS PostgreSQL with automated backups, ElastiCache Redis, private S3 with KMS, AWS Secrets Manager, CloudWatch/OpenTelemetry structured logs, HTTPS termination at ALB/Nginx, and multisig admin for `DocumentRegistry.sol`.

## Quick Docker Compose Startup

```bash
cp .env.example .env
# Edit .env with generated secrets and RPC settings
docker compose up -d --build
docker compose exec backend alembic upgrade head
```

## Health & Readiness Checks
- Backend liveness/readiness: `GET /api/v1/health` and `GET /api/v1/health/ready`
- Blockchain status: `GET /api/v1/blockchain/status`
