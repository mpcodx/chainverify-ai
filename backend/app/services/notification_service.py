"""Notification & Email Delivery Service (persisted + Celery/SMTP dispatch)."""

import logging
import smtplib
from datetime import UTC, datetime
from email.message import EmailMessage
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.models.analytics import Notification

logger = logging.getLogger(__name__)


def send_email_sync(recipient_email: str, subject: str, body: str) -> bool:
    settings = get_settings()
    if settings.email_backend == "console":
        logger.info("Email [console] to=%s subject=%s", recipient_email, subject)
        return True

    msg = EmailMessage()
    msg["From"] = settings.smtp_from_email
    msg["To"] = recipient_email
    msg["Subject"] = subject
    msg.set_content(body)

    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=15) as server:
            if settings.smtp_use_tls:
                server.starttls()
            if settings.smtp_username and settings.smtp_password:
                server.login(settings.smtp_username, settings.smtp_password)
            server.send_message(msg)
        return True
    except Exception:
        logger.exception("SMTP delivery failed for recipient=%s", recipient_email)
        return False


async def queue_notification(
    db: AsyncSession,
    recipient_email: str,
    notification_type: str,
    subject: str,
    body: str,
    user_id: UUID | None = None,
    organization_id: UUID | None = None,
) -> Notification:
    sent = send_email_sync(recipient_email, subject, body)
    notif = Notification(
        user_id=user_id,
        organization_id=organization_id,
        recipient_email=recipient_email,
        notification_type=notification_type,
        subject=subject,
        body=body,
        delivery_status="sent" if sent else "failed",
        sent_at=datetime.now(UTC) if sent else None,
    )
    db.add(notif)
    await db.flush()
    return notif
