"""Stdlib SMTP email OTP delivery helper (never fakes delivery or logs plaintext OTPs)."""

from email.message import EmailMessage
import os
import smtplib
import ssl


def get_smtp_status() -> dict[str, object]:
    host = (os.getenv("SUMERU_SMTP_HOST") or "").strip()
    sender = (os.getenv("SUMERU_SMTP_FROM") or "").strip()
    port_raw = (os.getenv("SUMERU_SMTP_PORT") or "587").strip()
    try:
        port = int(port_raw)
    except ValueError:
        port = 587
    configured = bool(host and sender)
    return {
        "configured": configured,
        "host": host if configured else "",
        "port": port,
        "from": sender if configured else "",
        "has_auth": bool((os.getenv("SUMERU_SMTP_USER") or "").strip() and (os.getenv("SUMERU_SMTP_PASSWORD") or "")),
    }


def send_otp_email(to_email: str, code: str, target_username: str, site_title: str) -> tuple[bool, str]:
    """Send a password-change OTP via configured SMTP. Returns (sent, message)."""
    status = get_smtp_status()
    if not status["configured"]:
        return (
            False,
            "Email delivery is not configured. Set SUMERU_SMTP_HOST, SUMERU_SMTP_PORT, SUMERU_SMTP_FROM (and optional SUMERU_SMTP_USER / SUMERU_SMTP_PASSWORD) in the environment.",
        )

    host = str(status["host"])
    port = int(status["port"])  # type: ignore[arg-type]
    sender = str(status["from"])
    user = (os.getenv("SUMERU_SMTP_USER") or "").strip()
    password = os.getenv("SUMERU_SMTP_PASSWORD") or ""

    msg = EmailMessage()
    msg["Subject"] = f"{site_title}: Admin Password Change Verification Code"
    msg["From"] = sender
    msg["To"] = to_email
    msg.set_content(
        f"A password change was requested for admin account '{target_username}'.\n\n"
        f"Your one-time verification code is: {code}\n\n"
        f"This code expires in 10 minutes. If you did not request this change, ignore this email."
    )

    try:
        context = ssl.create_default_context()
        if port == 465:
            with smtplib.SMTP_SSL(host, port, context=context, timeout=10) as server:
                if user and password:
                    server.login(user, password)
                server.send_message(msg)
        else:
            with smtplib.SMTP(host, port, timeout=10) as server:
                server.starttls(context=context)
                if user and password:
                    server.login(user, password)
                server.send_message(msg)
        return True, "Verification code sent."
    except Exception:
        return False, "Failed to deliver OTP email via SMTP. Check SMTP host, port, TLS, and credentials."


def send_inquiry_email(
    to_email: str,
    reference_id: str,
    full_name: str,
    company: str,
    business_email: str,
    phone: str | None,
    service_interested_in: str,
    message: str,
    site_title: str,
) -> tuple[bool, str]:
    """Send a submitted corporate contact inquiry via configured SMTP. Never fakes delivery."""
    status = get_smtp_status()
    if not status["configured"]:
        return False, "SMTP is not configured; inquiry saved to database only."

    host = str(status["host"])
    port = int(status["port"])  # type: ignore[arg-type]
    sender = str(status["from"])
    user = (os.getenv("SUMERU_SMTP_USER") or "").strip()
    password = os.getenv("SUMERU_SMTP_PASSWORD") or ""

    msg = EmailMessage()
    msg["Subject"] = f"[{reference_id}] New Inquiry from {full_name} ({company}) — {service_interested_in}"
    msg["From"] = sender
    msg["To"] = to_email
    msg["Reply-To"] = business_email
    msg.set_content(
        f"New corporate inquiry received on {site_title}\n"
        f"Reference ID: {reference_id}\n"
        f"Name: {full_name}\n"
        f"Company: {company}\n"
        f"Email: {business_email}\n"
        f"Phone: {phone or 'Not provided'}\n"
        f"Service: {service_interested_in}\n\n"
        f"Message:\n{message}\n"
    )

    try:
        context = ssl.create_default_context()
        if port == 465:
            with smtplib.SMTP_SSL(host, port, context=context, timeout=10) as server:
                if user and password:
                    server.login(user, password)
                server.send_message(msg)
        else:
            with smtplib.SMTP(host, port, timeout=10) as server:
                server.starttls(context=context)
                if user and password:
                    server.login(user, password)
                server.send_message(msg)
        return True, "Inquiry email sent."
    except Exception:
        return False, "Failed to deliver inquiry email via SMTP; inquiry saved to database."
