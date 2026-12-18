"""Bootstrap an initial Super Admin user from environment variables."""

import asyncio
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from sqlalchemy import select  # noqa: E402

from app.core.database import Base, get_engine, get_session_factory  # noqa: E402
from app.models.auth import User  # noqa: E402
from app.security.crypto import hash_password, validate_password_strength  # noqa: E402


async def main() -> None:
    email = os.environ.get("SEED_ADMIN_EMAIL")
    password = os.environ.get("SEED_ADMIN_PASSWORD")
    full_name = os.environ.get("SEED_ADMIN_NAME", "Platform Super Admin")
    if not email or not password:
        raise SystemExit("Set SEED_ADMIN_EMAIL and SEED_ADMIN_PASSWORD before running.")

    validate_password_strength(password)
    engine = get_engine()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    factory = get_session_factory()
    async with factory() as db:
        existing = (
            await db.execute(select(User).where(User.email == email.lower()))
        ).scalar_one_or_none()
        if existing:
            print(f"Admin {email} already exists.")
            return
        db.add(
            User(
                email=email.lower(),
                full_name=full_name,
                password_hash=hash_password(password),
                platform_role="super_admin",
                is_verified=True,
                is_active=True,
            )
        )
        await db.commit()
        print(f"Created Super Admin: {email}")


if __name__ == "__main__":
    asyncio.run(main())
