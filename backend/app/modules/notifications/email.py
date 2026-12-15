"""Outgoing email. Links carry one-time secrets, so they are never sent to the logger."""

import asyncio
import logging
import smtplib
import ssl
import sys
from dataclasses import dataclass
from email.message import EmailMessage
from typing import Protocol

from app.core.config import Settings

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Email:
    to: str
    subject: str
    body: str


class EmailSender(Protocol):
    async def send(self, email: Email) -> None: ...


class ConsoleEmailSender:
    """Local development only; settings reject it in staging and production."""

    async def send(self, email: Email) -> None:
        sys.stdout.write(
            f"\n--- EMAIL to {email.to}: {email.subject} ---\n{email.body}\n---------\n"
        )


class SmtpEmailSender:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    async def send(self, email: Email) -> None:
        await asyncio.to_thread(self._send, email)

    def _send(self, email: Email) -> None:
        settings = self.settings
        message = EmailMessage()
        message["From"] = settings.email_from
        message["To"] = email.to
        message["Subject"] = email.subject
        message.set_content(email.body)
        assert settings.smtp_host  # noqa: S101 - guaranteed by settings validation
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=15) as smtp:
            smtp.starttls(context=ssl.create_default_context())
            if settings.smtp_username and settings.smtp_password:
                smtp.login(settings.smtp_username, settings.smtp_password.get_secret_value())
            smtp.send_message(message)


def create_email_sender(settings: Settings) -> EmailSender:
    return SmtpEmailSender(settings) if settings.email_backend == "smtp" else ConsoleEmailSender()


async def deliver(sender: EmailSender, email: Email) -> None:
    """Background-task wrapper: a mail failure is logged, and the user can ask to resend."""
    try:
        await sender.send(email)
    except Exception as exc:
        logger.error("email delivery failed", extra={"error_type": type(exc).__name__})
