"""Email delivery for FinSight AI one-time passwords."""

import smtplib
import ssl
from email.message import EmailMessage

from backend.app.core.config import get_settings


def send_login_otp(destination: str, otp: str) -> None:
    """Send an OTP using SMTP settings; raises if delivery is not configured."""
    settings = get_settings()
    required = (
        settings.SMTP_HOST,
        settings.SMTP_USERNAME,
        settings.SMTP_PASSWORD,
        settings.SMTP_FROM_EMAIL,
    )
    if not all(required):
        raise RuntimeError(
            "SMTP is not configured. Set SMTP_HOST, SMTP_USERNAME, "
            "SMTP_PASSWORD and SMTP_FROM_EMAIL in the backend .env file."
        )

    message = EmailMessage()
    message["Subject"] = "Your FinSight AI login code"
    message["From"] = settings.SMTP_FROM_EMAIL
    message["To"] = destination
    message.set_content(
        f"Your FinSight AI verification code is {otp}. "
        "It expires in 5 minutes and can only be used once. "
        "If you did not request this code, you can ignore this email."
    )

    context = ssl.create_default_context()
    if settings.SMTP_USE_SSL:
        with smtplib.SMTP_SSL(
            settings.SMTP_HOST, settings.SMTP_PORT, context=context, timeout=15
        ) as server:
            server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
            server.send_message(message)
    else:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=15) as server:
            server.ehlo()
            if settings.SMTP_USE_TLS:
                server.starttls(context=context)
                server.ehlo()
            server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
            server.send_message(message)
