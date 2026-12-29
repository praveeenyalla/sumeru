"""Outbound email delivery helper supporting Resend HTTPS API (Render-friendly) and SMTP.

Never fakes delivery, never stores or logs plaintext OTPs or passwords.
"""

from email.message import EmailMessage
import json
import os
import smtplib
import ssl
import urllib.error
import urllib.request


def get_smtp_status() -> dict[str, object]:
    resend_key = (os.getenv("RESEND_API_KEY") or "").strip()
    resend_from = (os.getenv("RESEND_FROM") or "").strip() or (os.getenv("SUMERU_SMTP_FROM") or "").strip()

    host = (os.getenv("SUMERU_SMTP_HOST") or "").strip()
    sender = (os.getenv("SUMERU_SMTP_FROM") or "").strip()
    port_raw = (os.getenv("SUMERU_SMTP_PORT") or "587").strip()
    try:
        port = int(port_raw)
    except ValueError:
        port = 587

    resend_configured = bool(resend_key)
    smtp_configured = bool(host and sender)
    active_provider = "resend" if resend_configured else ("smtp" if smtp_configured else "none")

    return {
        "configured": resend_configured or smtp_configured,
        "active_provider": active_provider,
        "resend_configured": resend_configured,
        "resend_from": resend_from or "onboarding@resend.dev",
        "smtp_configured": smtp_configured,
        "host": host if smtp_configured else "",
        "port": port,
        "from": sender if smtp_configured else (resend_from or ""),
        "has_auth": bool((os.getenv("SUMERU_SMTP_USER") or "").strip() and (os.getenv("SUMERU_SMTP_PASSWORD") or "")),
    }


def _send_via_resend(to_email: str, subject: str, body: str, reply_to: str | None = None) -> tuple[bool, str]:
    api_key = (os.getenv("RESEND_API_KEY") or "").strip()
    sender = (os.getenv("RESEND_FROM") or "").strip() or (os.getenv("SUMERU_SMTP_FROM") or "").strip() or "onboarding@resend.dev"
    payload: dict[str, object] = {
        "from": sender,
        "to": [to_email],
        "subject": subject,
        "text": body,
    }
    if reply_to:
        payload["reply_to"] = reply_to

    req = urllib.request.Request(
        "https://api.resend.com/emails",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "User-Agent": "sumeru-enterprise-app/1.0",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            if 200 <= resp.status < 300:
                return True, f"Sent via Resend HTTPS API (HTTP {resp.status})."
            return False, f"Resend returned HTTP {resp.status}."
    except urllib.error.HTTPError as e:
        try:
            err_body = e.read().decode("utf-8", errors="ignore")[:220]
        except Exception:
            err_body = str(e)
        return False, f"Resend HTTP {e.code}: {err_body}"
    except Exception as e:
        return False, f"Resend request failed: {type(e).__name__}: {str(e)[:180]}"


def _send_via_smtp(to_email: str, subject: str, body: str, reply_to: str | None = None) -> tuple[bool, str]:
    status = get_smtp_status()
    host = str(status["host"])
    port = int(status["port"])  # type: ignore[arg-type]
    sender = str(status["from"])
    user = (os.getenv("SUMERU_SMTP_USER") or "").strip()
    password = os.getenv("SUMERU_SMTP_PASSWORD") or ""

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = to_email
    if reply_to:
        msg["Reply-To"] = reply_to
    msg.set_content(body)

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
        return True, f"Sent via SMTP ({host}:{port})."
    except Exception as e:
        return False, f"SMTP ({host}:{port}) failed: {type(e).__name__}: {str(e)[:180]}"


def send_email_detailed(
    to_email: str,
    subject: str,
    body: str,
    reply_to: str | None = None,
) -> tuple[bool, str, str]:
    """Send an email using Resend HTTPS (preferred) or SMTP.

    Returns (success, provider, detail).
    """
    status = get_smtp_status()
    if status["resend_configured"]:
        ok, detail = _send_via_resend(to_email, subject, body, reply_to=reply_to)
        return ok, "resend", detail
    if status["smtp_configured"]:
        ok, detail = _send_via_smtp(to_email, subject, body, reply_to=reply_to)
        return ok, "smtp", detail
    return (
        False,
        "none",
        "No email provider configured. Set RESEND_API_KEY (+ RESEND_FROM) for HTTPS delivery on Render Free, or SUMERU_SMTP_HOST / SUMERU_SMTP_PORT / SUMERU_SMTP_FROM.",
    )


def send_otp_email(to_email: str, code: str, target_username: str, site_title: str) -> tuple[bool, str]:
    """Send a password-change OTP via configured email provider."""
    subject = f"{site_title}: Admin Password Change Verification Code"
    body = (
        f"A password change was requested for admin account '{target_username}'.\n\n"
        f"Your one-time verification code is: {code}\n\n"
        f"This code expires in 10 minutes. If you did not request this change, ignore this email."
    )
    ok, _provider, detail = send_email_detailed(to_email, subject, body)
    return ok, ("Verification code sent." if ok else detail)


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
    """Backward-compatible wrapper returning (success, detail)."""
    ok, _provider, detail = send_inquiry_email_detailed(
        to_email=to_email,
        reference_id=reference_id,
        full_name=full_name,
        company=company,
        business_email=business_email,
        phone=phone,
        service_interested_in=service_interested_in,
        message=message,
        site_title=site_title,
    )
    return ok, detail


def send_inquiry_email_detailed(
    to_email: str,
    reference_id: str,
    full_name: str,
    company: str,
    business_email: str,
    phone: str | None,
    service_interested_in: str,
    message: str,
    site_title: str,
) -> tuple[bool, str, str]:
    """Send a corporate contact inquiry and return (success, provider, detail)."""
    subject = f"[{reference_id}] New Inquiry from {full_name} ({company}) — {service_interested_in}"
    body = (
        f"New corporate inquiry received on {site_title}\n"
        f"Reference ID: {reference_id}\n"
        f"Name: {full_name}\n"
        f"Company: {company}\n"
        f"Email: {business_email}\n"
        f"Phone: {phone or 'Not provided'}\n"
        f"Service: {service_interested_in}\n\n"
        f"Message:\n{message}\n"
    )
    return send_email_detailed(to_email, subject, body, reply_to=business_email)
