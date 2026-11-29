"""
Campus Connect Email Delivery Service (FR-AUTH-1, SEC-EMAIL-OTP)

Handles transactional email delivery for student account email verification.

Delivery modes
--------------
- SMTP configured (SMTP_HOST set): sends a real email to the recipient inbox via
  STARTTLS (port 587) or SSL (port 465). Tested and confirmed working with Gmail
  SMTP using an App Password.
- SMTP not configured + development environment: prints the OTP to the backend
  terminal for friction-free local testing without an external mail server.
- SMTP not configured + production environment: raises EmailDeliveryError.
  Production must never silently swallow verification emails.

Security notes
--------------
- OTPs are never logged at INFO/WARNING/ERROR level in production.
- SMTP credentials are never included in exception messages or error responses.
- TLS/STARTTLS is enforced for all non-SSL connections.
"""
from email.header import Header
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.utils import formataddr
import logging
import smtplib
import sys

import anyio

from app.core.config import settings

logger = logging.getLogger("campus_connect.email")


class EmailDeliveryError(Exception):
    """Raised when an email cannot be sent due to network or SMTP failure."""
    pass


def _build_otp_message(to_email: str, otp: str, user_name: str) -> MIMEMultipart:
    """Constructs multipart text + HTML email for 6-digit verification code."""
    msg = MIMEMultipart("alternative")
    msg["Subject"] = "Campus Connect — Your 6-Digit Verification Code"
    msg["From"] = formataddr((str(Header(settings.smtp_from_name, "utf-8")), settings.smtp_from_email))
    msg["To"] = to_email

    text_body = f"""Hello {user_name},

Thank you for registering on Campus Connect (Thapar Institute).

Your 6-digit verification code is: {otp}

This code will expire in 10 minutes. For your security, never share this code
with anyone, including Campus Connect staff.

If you did not request this registration, you can safely ignore this email.

— Campus Connect Team
Thapar Institute of Engineering & Technology
"""

    html_body = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Campus Connect — Email Verification</title>
  <style>
    body {{
      font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto,
                   Helvetica, Arial, sans-serif;
      background-color: #f7f8fc;
      margin: 0;
      padding: 30px;
    }}
    .card {{
      max-width: 520px;
      margin: 0 auto;
      background: #ffffff;
      border-radius: 16px;
      border: 1px solid #e2e8f0;
      padding: 40px 36px;
      box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05);
    }}
    .logo-wrap {{
      margin-bottom: 24px;
    }}
    .logo {{
      display: inline-block;
      background: #0f172a;
      color: #ffffff;
      font-weight: 700;
      font-size: 18px;
      border-radius: 10px;
      width: 40px;
      height: 40px;
      line-height: 40px;
      text-align: center;
    }}
    .brand {{
      display: inline-block;
      vertical-align: middle;
      margin-left: 10px;
      font-size: 16px;
      font-weight: 600;
      color: #0f172a;
    }}
    h2 {{
      color: #0f172a;
      font-size: 22px;
      margin: 0 0 12px;
    }}
    p {{
      color: #475569;
      font-size: 14px;
      line-height: 1.65;
      margin: 8px 0;
    }}
    .otp-box {{
      background: #f8fafc;
      border: 2px dashed #cbd5e1;
      border-radius: 12px;
      text-align: center;
      padding: 20px;
      margin: 28px 0;
    }}
    .otp-label {{
      font-size: 11px;
      text-transform: uppercase;
      letter-spacing: 1.5px;
      color: #94a3b8;
      margin-bottom: 8px;
    }}
    .otp-code {{
      font-family: 'SF Mono', Monaco, Consolas, 'Courier New', monospace;
      font-size: 36px;
      font-weight: 700;
      letter-spacing: 10px;
      color: #4338ca;
    }}
    .otp-expiry {{
      font-size: 12px;
      color: #64748b;
      margin-top: 8px;
    }}
    .security-note {{
      background: #fef9c3;
      border: 1px solid #fde68a;
      border-radius: 8px;
      padding: 10px 14px;
      font-size: 13px;
      color: #78350f;
      margin: 20px 0;
    }}
    .notice {{
      font-size: 12px;
      color: #94a3b8;
      margin-top: 24px;
      border-top: 1px solid #f1f5f9;
      padding-top: 16px;
      line-height: 1.6;
    }}
  </style>
</head>
<body>
  <div class="card">
    <div class="logo-wrap">
      <span class="logo">C</span>
      <span class="brand">Campus Connect</span>
    </div>

    <h2>Verify your email address</h2>
    <p>Hello <strong>{user_name}</strong>,</p>
    <p>
      Welcome to <strong>Campus Connect</strong> at Thapar Institute of Engineering &amp;
      Technology. Please use the verification code below to activate your student account.
    </p>

    <div class="otp-box">
      <div class="otp-label">Verification Code</div>
      <div class="otp-code">{otp}</div>
      <div class="otp-expiry">Valid for <strong>10 minutes</strong> · Single use only</div>
    </div>

    <div class="security-note">
      🔒 <strong>Never share this code with anyone</strong>, including Campus Connect
      staff. We will never ask for your verification code.
    </div>

    <p>
      If you did not create a Campus Connect account, you can safely ignore this email.
      No action is required.
    </p>

    <div class="notice">
      Sent by Campus Connect &mdash; Thapar Institute of Engineering &amp; Technology<br>
      This is an automated message. Please do not reply to this email.
    </div>
  </div>
</body>
</html>
"""

    msg.attach(MIMEText(text_body, "plain", "utf-8"))
    msg.attach(MIMEText(html_body, "html", "utf-8"))
    return msg


def _send_smtp_sync(msg: MIMEMultipart, to_email: str) -> None:
    """
    Synchronous SMTP delivery, executed in a thread pool to avoid blocking the
    async event loop.

    Supports:
    - Port 465  → SMTP_SSL (implicit TLS, no STARTTLS)
    - Port 587  → SMTP + EHLO + STARTTLS (Gmail, Outlook, most providers)
    - Other     → SMTP + EHLO, with optional STARTTLS when smtp_use_tls=True

    Credentials are stripped from exception messages before re-raising to
    prevent accidental exposure in logs or HTTP error responses.
    """
    host = settings.smtp_host
    port = settings.smtp_port
    timeout = settings.smtp_timeout_seconds

    server = None
    try:
        if port == 465:
            server = smtplib.SMTP_SSL(host, port, timeout=timeout)
        else:
            server = smtplib.SMTP(host, port, timeout=timeout)

        server.ehlo()

        if settings.smtp_use_tls and port != 465:
            server.starttls()
            server.ehlo()

        if settings.smtp_username and settings.smtp_password:
            server.login(settings.smtp_username, settings.smtp_password)

        server.send_message(msg)

    except smtplib.SMTPAuthenticationError:
        # Authentication failure — log a safe message, never expose credentials
        logger.error(
            "SMTP authentication failed. Verify SMTP_USERNAME and SMTP_PASSWORD "
            "(for Gmail use an App Password, not your account password)."
        )
        raise EmailDeliveryError(
            "Email delivery failed: SMTP authentication error. "
            "Check SMTP credentials in your environment configuration."
        )
    except smtplib.SMTPConnectError as exc:
        logger.error(f"SMTP connection to {host}:{port} failed: {type(exc).__name__}")
        raise EmailDeliveryError(
            f"Email delivery failed: could not connect to SMTP server {host}:{port}."
        ) from exc
    except Exception as exc:
        # Generic fallback — log the type only, suppress any credential values
        logger.error(f"SMTP delivery failed to {to_email}: {type(exc).__name__}: {exc}")
        raise EmailDeliveryError("Email delivery failed. Check server logs for details.") from exc
    finally:
        if server is not None:
            try:
                server.quit()
            except Exception:
                pass


async def send_verification_otp_email(to_email: str, otp: str, user_name: str = "Student") -> bool:
    """
    Dispatches the email verification OTP to the registering user's inbox.

    Behaviour by configuration
    --------------------------
    SMTP_HOST configured:
        Sends a real email to `to_email` using the configured SMTP server.
        Works with Gmail (port 587 + STARTTLS + App Password) and any standard
        SMTP provider. The OTP is delivered to the actual recipient inbox.

    SMTP_HOST empty + ENVIRONMENT=development:
        Prints the OTP to the backend terminal (stdout). Useful for local
        development when no SMTP server is available. The OTP is NEVER printed
        in production or exposed in API responses.

    SMTP_HOST empty + ENVIRONMENT=production:
        Raises EmailDeliveryError immediately. Production must have SMTP
        configured — silent fallback is not permitted.

    Security guarantees
    -------------------
    - OTPs are never included in logger.error / logger.warning calls.
    - SMTP credentials are never included in raised exceptions.
    - Dev simulation is strictly gated to non-production environments.
    """
    smtp_configured = bool(settings.smtp_host and settings.smtp_host.strip())

    if not smtp_configured:
        if settings.environment == "production":
            raise EmailDeliveryError(
                "SMTP_HOST must be configured in production. "
                "Email verification cannot proceed without a mail server."
            )

        # Development / test simulation — print OTP to terminal only
        if settings.environment != "test":
            sys.stdout.write(
                "\n"
                "┌────────────────────────────────────────────────────────────┐\n"
                f"│ [DEV SIMULATION] Email OTP for: {to_email:<26} │\n"
                f"│ Verification Code:             {otp:<26} │\n"
                "│ Expiry: 10 minutes                                         │\n"
                "└────────────────────────────────────────────────────────────┘\n\n"
            )
            sys.stdout.flush()
            logger.info("[DEV EMAIL SIMULATION] Verification OTP printed to terminal for %s", to_email)

        return True

    # SMTP is configured — send a real email
    msg = _build_otp_message(to_email, otp, user_name)
    await anyio.to_thread.run_sync(_send_smtp_sync, msg, to_email)
    logger.info("Verification OTP email delivered successfully to %s", to_email)
    return True
