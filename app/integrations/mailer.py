"""Invio email via SMTP."""

from __future__ import annotations

import html
import re
import smtplib
import ssl
from dataclasses import dataclass, field
from email.message import EmailMessage
from email.utils import formataddr, make_msgid

from app.config import Settings, get_settings
from app.integrations import IntegrationError


@dataclass
class OutgoingMail:
    sender: str
    to: str
    subject: str
    html_body: str
    cc: list[str] = field(default_factory=list)
    bcc: list[str] = field(default_factory=list)


def html_to_text(body: str) -> str:
    text = re.sub(r"(?is)<(script|style|head).*?</\1>", "", body)
    text = re.sub(r"(?i)<br\s*/?>|</p>|</tr>|</h\d>|</div>", "\n", text)
    text = re.sub(r"<[^>]+>", "", text)
    text = html.unescape(text)
    return re.sub(r"\n\s*\n+", "\n\n", text).strip()


def build_message(mail: OutgoingMail, settings: Settings) -> EmailMessage:
    msg = EmailMessage()
    msg["Subject"] = mail.subject
    msg["From"] = formataddr((settings.mail_sender_name, mail.sender))
    msg["To"] = mail.to
    msg["Reply-To"] = mail.sender
    if mail.cc:
        msg["Cc"] = ", ".join(mail.cc)
    msg["Message-ID"] = make_msgid(domain=mail.sender.rsplit("@", 1)[-1])
    msg.set_content(html_to_text(mail.html_body))
    msg.add_alternative(mail.html_body, subtype="html")
    return msg


def send_mail(mail: OutgoingMail, settings: Settings | None = None) -> None:
    settings = settings or get_settings()
    if not settings.smtp_configured:
        raise IntegrationError("SMTP non configurato: impossibile inviare l'email.")
    msg = build_message(mail, settings)
    recipients = [mail.to, *mail.cc, *mail.bcc]
    try:
        if settings.smtp_security == "ssl":
            server: smtplib.SMTP = smtplib.SMTP_SSL(
                settings.smtp_host,
                settings.smtp_port,
                timeout=settings.smtp_timeout,
                context=ssl.create_default_context(),
            )
        else:
            server = smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=settings.smtp_timeout)
        with server:
            if settings.smtp_security == "starttls":
                server.starttls(context=ssl.create_default_context())
            if settings.smtp_username:
                server.login(settings.smtp_username, settings.smtp_password)
            server.send_message(msg, from_addr=mail.sender, to_addrs=recipients)
    except (smtplib.SMTPException, OSError) as exc:
        raise IntegrationError(f"Invio non riuscito: {exc}") from exc
