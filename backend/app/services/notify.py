import asyncio
import logging
import smtplib
from email.message import EmailMessage

from app.core.config import Settings

log = logging.getLogger(__name__)


class Mailer:
    """Optional email. A mail problem is written to the log and never stops an alert."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._running: set[asyncio.Task] = set()

    @property
    def is_on(self) -> bool:
        s = self._settings
        return bool(s.smtp_host and s.smtp_user and s.smtp_password)

    def alert(self, subject: str, body: str) -> None:
        if self._settings.alert_email:
            self.send(self._settings.alert_email, subject, body)

    def send(self, to: str, subject: str, body: str) -> None:
        if not self.is_on:
            return
        task = asyncio.create_task(asyncio.to_thread(self._deliver, to, subject, body))
        self._running.add(task)
        task.add_done_callback(self._running.discard)

    def _deliver(self, to: str, subject: str, body: str) -> None:
        s = self._settings
        message = EmailMessage()
        message["From"], message["To"], message["Subject"] = s.smtp_user, to, subject
        message.set_content(body)
        try:
            with smtplib.SMTP(s.smtp_host, s.smtp_port, timeout=15) as server:
                server.starttls()
                server.login(s.smtp_user, s.smtp_password.get_secret_value())
                server.send_message(message)
        except (OSError, smtplib.SMTPException) as error:
            log.warning("Email was not sent: %s", type(error).__name__)
