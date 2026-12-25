"""
Gmail SMTP email delivery service for CineHub AI OTP codes.

Reads SMTP_HOST, SMTP_PORT, SMTP_EMAIL, and SMTP_APP_PASSWORD from backend/.env.
Never hardcodes credentials or logs OTP values in production code.
"""

from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import html
import logging
import smtplib
import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)


class EmailDeliveryError(RuntimeError):
    """Raised when sending an OTP email via Gmail SMTP fails."""


def _build_otp_email(recipient_email: str, recipient_name: str, otp_code: str, purpose: str) -> MIMEMultipart:
    if purpose == "password_reset":
        subject = "CineHub AI — Password Reset OTP"
        heading = "Reset Your Password"
        intro = "We received a request to reset the password for your CineHub AI account."
        note = "If you did not request a password reset, you can safely ignore this email."
    else:
        subject = "CineHub AI — Verify Your Email"
        heading = "Verify Your Email Address"
        intro = "Welcome to CineHub AI! Enter the code below to verify your email address and activate your account."
        note = "If you did not create a CineHub AI account, you can safely ignore this email."

    expire_minutes = settings.otp_expire_minutes
    safe_name = html.escape(recipient_name)
    sender_display = settings.email_from or f"{settings.smtp_from_name} <{settings.smtp_email}>"

    text_body = (
        f"Hi {recipient_name},\n\n"
        f"{intro}\n\n"
        f"Your 6-digit OTP code: {otp_code}\n"
        f"This code expires in {expire_minutes} minutes.\n\n"
        f"{note}\n\n"
        f"— CineHub AI Team"
    )

    html_body = f"""\
<!doctype html>
<html>
  <body style="margin:0;padding:0;background-color:#07080d;font-family:Arial,Helvetica,sans-serif;color:#f4f4f5;">
    <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background-color:#07080d;padding:32px 16px;">
      <tr>
        <td align="center">
          <table role="presentation" width="100%" style="max-width:480px;background-color:#10131e;border:1px solid rgba(255,255,255,0.1);border-radius:16px;padding:32px;">
            <tr>
              <td>
                <p style="margin:0;font-size:13px;letter-spacing:2px;text-transform:uppercase;color:#f5b841;font-weight:bold;">
                  CineHub AI
                </p>
                <h1 style="margin:12px 0 8px;font-size:22px;color:#ffffff;">
                  {heading}
                </h1>
                <p style="margin:0 0 24px;font-size:14px;line-height:1.6;color:#a1a1aa;">
                  Hi {safe_name}, {intro}
                </p>
                <div style="background-color:#07080d;border:1px solid rgba(245,184,65,0.35);border-radius:12px;padding:18px;text-align:center;">
                  <span style="font-size:32px;font-weight:bold;letter-spacing:10px;color:#f5b841;font-family:Consolas,monospace;">
                    {otp_code}
                  </span>
                </div>
                <p style="margin:18px 0 0;font-size:13px;color:#d4d4d8;text-align:center;">
                  This code expires in <strong>{expire_minutes} minutes</strong>. Never share it with anyone.
                </p>
                <hr style="margin:24px 0;border:none;border-top:1px solid rgba(255,255,255,0.08);" />
                <p style="margin:0;font-size:12px;line-height:1.5;color:#71717a;">
                  {note}
                </p>
              </td>
            </tr>
          </table>
        </td>
      </tr>
    </table>
  </body>
</html>
"""

    message = MIMEMultipart("alternative")
    message["Subject"] = subject
    message["From"] = sender_display
    message["To"] = recipient_email
    message.attach(MIMEText(text_body, "plain", "utf-8"))
    message.attach(MIMEText(html_body, "html", "utf-8"))
    return message


def send_otp_email(recipient_email: str, recipient_name: str, otp_code: str, purpose: str) -> None:
    """
    Send a 6-digit OTP email through Gmail SMTP.

    Supports port 587 (STARTTLS, recommended) and port 465 (SSL).
    Raises EmailDeliveryError with a beginner-friendly message on failure.
    """
    if settings.resend_api_key:
        if not settings.email_from:
            raise EmailDeliveryError("Set EMAIL_FROM to your verified email sender.")
        message = _build_otp_email(recipient_email, recipient_name, otp_code, purpose)
        parts = message.get_payload()
        try:
            response = httpx.post(
                "https://api.resend.com/emails",
                headers={"Authorization": f"Bearer {settings.resend_api_key}"},
                json={
                    "from": settings.email_from,
                    "to": [recipient_email],
                    "subject": str(message["Subject"]),
                    "text": parts[0].get_payload(decode=True).decode("utf-8"),
                    "html": parts[1].get_payload(decode=True).decode("utf-8"),
                },
                timeout=15,
            )
            response.raise_for_status()
        except httpx.HTTPError as exc:
            response = getattr(exc, "response", None)
            status_code = response.status_code if response is not None else "n/a"
            logger.error("Email API delivery failed (%s, status %s).", type(exc).__name__, status_code)
            raise EmailDeliveryError(
                "The email provider rejected delivery. Check the Resend API key, sender address, and recipient restrictions."
            ) from exc
        logger.info("OTP email accepted by Resend for delivery.")
        return

    if not settings.smtp_configured:
        raise EmailDeliveryError(
            "Gmail SMTP is not configured. Set SMTP_EMAIL and SMTP_APP_PASSWORD in backend/.env."
        )

    message = _build_otp_email(recipient_email, recipient_name, otp_code, purpose)

    try:
        if settings.smtp_port == 465:
            with smtplib.SMTP_SSL(settings.smtp_host, settings.smtp_port, timeout=15) as server:
                server.login(settings.smtp_email, settings.smtp_app_password)
                server.send_message(message)
        else:
            with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=15) as server:
                server.ehlo()
                server.starttls()
                server.ehlo()
                server.login(settings.smtp_email, settings.smtp_app_password)
                server.send_message(message)
        logger.info("OTP email accepted by Gmail SMTP for delivery.")
    except smtplib.SMTPAuthenticationError as exc:
        logger.error("SMTP authentication failed for configured account: %s", exc)
        raise EmailDeliveryError(
            "Gmail SMTP rejected the credentials. Use a valid 16-character Gmail App Password in backend/.env."
        ) from exc
    except (smtplib.SMTPException, OSError) as exc:
        logger.error("Failed to send OTP email via SMTP: %s", exc)
        raise EmailDeliveryError(
            "Could not send through Gmail SMTP. Railway Free/Trial/Hobby blocks SMTP; configure RESEND_API_KEY and EMAIL_FROM for hosted delivery."
        ) from exc
