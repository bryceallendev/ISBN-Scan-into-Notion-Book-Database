"""Optional run-summary email. Skipped entirely when SMTP is not configured,
and only connects to the mail server when there is something to report."""
from __future__ import annotations

import smtplib
from email.mime.text import MIMEText

from .config import EmailSettings


def send_summary(settings: EmailSettings, subject: str, body: str) -> None:
    message = MIMEText(body, "plain", "utf-8")
    message["Subject"] = subject
    message["From"] = settings.sender
    message["To"] = settings.recipient
    with smtplib.SMTP(settings.host, settings.port, timeout=30) as smtp:
        smtp.starttls()
        if settings.username:
            smtp.login(settings.username, settings.password)
        smtp.sendmail(settings.sender, [settings.recipient], message.as_string())
