"""Environment-configured email delivery service (Resend API or SMTP).

Honesty policy:
- Never hardcodes credentials.
- When `EMAIL_PROVIDER` is unset (`none`) or missing required env vars, `send_email()`
  returns `{"sent": False, "provider": "none", "reason": "not_configured"}` and never
  pretends an email was delivered.
"""
from __future__ import annotations

import logging
import smtplib
from email.message import EmailMessage
from typing import Any, Dict

import httpx

from app.core.config import get_settings

logger = logging.getLogger(__name__)


def get_email_status() -> Dict[str, Any]:
    settings = get_settings()
    provider = settings.active_email_provider
    return {
        "configured": provider != "none",
        "provider": provider,
    }


def send_email(to_email: str, subject: str, text_body: str, html_body: str | None = None) -> Dict[str, Any]:
    settings = get_settings()
    provider = settings.active_email_provider
    if provider == "none":
        return {"sent": False, "provider": "none", "reason": "not_configured"}

    if provider == "resend":
        try:
            payload: Dict[str, Any] = {
                "from": settings.EMAIL_FROM,
                "to": [to_email],
                "subject": subject,
                "text": text_body,
            }
            if html_body:
                payload["html"] = html_body
            with httpx.Client(timeout=10.0) as client:
                resp = client.post(
                    "https://api.resend.com/emails",
                    headers={"Authorization": f"Bearer {settings.RESEND_API_KEY}"},
                    json=payload,
                )
            if 200 <= resp.status_code < 300:
                return {"sent": True, "provider": "resend"}
            logger.warning("Resend email delivery failed with HTTP %s", resp.status_code)
            return {"sent": False, "provider": "resend", "reason": f"http_{resp.status_code}"}
        except Exception as exc:
            logger.warning("Resend email error: %s", exc)
            return {"sent": False, "provider": "resend", "reason": str(exc)}

    if provider == "smtp":
        try:
            msg = EmailMessage()
            msg["Subject"] = subject
            msg["From"] = settings.EMAIL_FROM
            msg["To"] = to_email
            msg.set_content(text_body)
            if html_body:
                msg.add_alternative(html_body, subtype="html")

            with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as server:
                if settings.SMTP_USE_TLS:
                    server.starttls()
                if settings.SMTP_USERNAME and settings.SMTP_PASSWORD:
                    server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
                server.send_message(msg)
            return {"sent": True, "provider": "smtp"}
        except Exception as exc:
            logger.warning("SMTP email error: %s", exc)
            return {"sent": False, "provider": "smtp", "reason": str(exc)}

    return {"sent": False, "provider": "none", "reason": "unknown_provider"}
