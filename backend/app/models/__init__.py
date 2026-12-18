"""Export all SQLAlchemy models for Alembic metadata discovery."""

from app.core.database import Base
from app.models.analytics import AIAnalysisResult, AuditLog, Notification, VerificationLog
from app.models.auth import Permission, RefreshToken, Role, RolePermission, User, UserSession
from app.models.blockchain import (
    BlockchainContract,
    BlockchainEvent,
    BlockchainNetwork,
    BlockchainTransaction,
)
from app.models.document import (
    Document,
    DocumentCategory,
    DocumentCommitment,
    DocumentRevocation,
    DocumentTemplate,
    DocumentVersion,
)
from app.models.organization import (
    ApiKey,
    Organization,
    OrganizationMember,
    OrganizationVerificationDocument,
)

__all__ = [
    "Base",
    "Role",
    "Permission",
    "RolePermission",
    "User",
    "UserSession",
    "RefreshToken",
    "Organization",
    "OrganizationMember",
    "OrganizationVerificationDocument",
    "ApiKey",
    "DocumentCategory",
    "DocumentTemplate",
    "Document",
    "DocumentVersion",
    "DocumentCommitment",
    "DocumentRevocation",
    "BlockchainNetwork",
    "BlockchainContract",
    "BlockchainTransaction",
    "BlockchainEvent",
    "VerificationLog",
    "AuditLog",
    "Notification",
    "AIAnalysisResult",
]
