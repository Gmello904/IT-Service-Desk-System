import logging
import smtplib
from email.message import EmailMessage

from .config import settings

logger = logging.getLogger("servicedesk.email")


def send_email(to: str | list[str], subject: str, body: str) -> None:
    """Send an email. Designed to run as a background task; never raises."""
    recipients = [to] if isinstance(to, str) else [r for r in to if r]
    if not recipients:
        return

    if not settings.smtp_host:
        logger.info("EMAIL (SMTP not configured) to=%s subject=%s\n%s", recipients, subject, body)
        return

    msg = EmailMessage()
    msg["From"] = settings.mail_from
    msg["To"] = ", ".join(recipients)
    msg["Subject"] = subject
    msg.set_content(body)
    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as smtp:
            if settings.smtp_user:
                smtp.starttls()
                smtp.login(settings.smtp_user, settings.smtp_password)
            smtp.send_message(msg)
    except Exception:  # noqa: BLE001 - notifications must never break a request
        logger.exception("Failed to send email to %s", recipients)
