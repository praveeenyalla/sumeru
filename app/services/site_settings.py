"""Shared site settings, safe URL checks, and timezone-aware date/time formatting."""

import datetime
from typing import Optional
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from app.models.db_models import SiteSetting

DEFAULT_SETTINGS: dict[str, str] = {
    "under_construction": "false",
    "cache_version": "20261222-13",
    "site_title": "Sumeru Technologies LLC",
    "site_tagline": "Official SAP Partner | Enterprise Technology, Consulting & IT Solutions",
    "site_logo": "/static/images/sumeru/SUMERU_New-mobile.png",
    "site_icon": "/static/images/sumeru/SUMERU_New-mobile.png",
    "site_url": "https://sumerutechnologies.com",
    "home_url": "https://sumerutechnologies.com",
    "admin_email": "HR@sumerutechnologies.com",
    "public_contact_email": "HR@sumerutechnologies.com",
    "membership_open": "false",
    "default_user_role": "Editor",
    "default_theme": "light",
    "header_cta_label": "Contact us",
    "footer_description": "Sumeru Technologies is a global software services company providing consulting, systems integration, and outsourcing solutions to organizations worldwide since 1994.",
    "contact_form_heading": "Send Corporate Inquiry",
    "contact_form_button": "SEND INQUIRY",
    "contact_service_options": "Consulting\nEnterprise Solutions\nSAP\nInformation Management\nProfessional Services\nOutsourcing\nOther",
    "contact_sla_note": "Enterprise inquiries are acknowledged and routed to an assigned practice director within 1 business day.",
    "require_password_otp": "true",
    "site_language": "en-US",
    "site_timezone": "America/Chicago",
    "date_format": "YYYY-MM-DD",
    "time_format": "h:mm A",
    "sap_partner_note": "Sumeru Technologies is an official SAP partner supporting enterprise SAP initiatives and future SAP talent requirements.",
    "maintenance_message": "We are performing scheduled enterprise architecture updates. Please check back shortly.",
}

LANGUAGE_CHOICES: list[tuple[str, str]] = [
    ("en-US", "English (United States)"),
    ("en-GB", "English (United Kingdom)"),
    ("en-CA", "English (Canada)"),
    ("en-IN", "English (India)"),
    ("es-ES", "Español (España)"),
    ("de-DE", "Deutsch (Deutschland)"),
    ("fr-FR", "Français (France)"),
]

TIMEZONE_CHOICES: list[str] = [
    "UTC",
    "America/Chicago",
    "America/New_York",
    "America/Denver",
    "America/Los_Angeles",
    "America/Toronto",
    "Europe/London",
    "Europe/Madrid",
    "Europe/Berlin",
    "Europe/Paris",
    "Asia/Kolkata",
    "Asia/Singapore",
]

DATE_FORMAT_MAP: dict[str, str] = {
    "YYYY-MM-DD": "%Y-%m-%d",
    "MMM D, YYYY": "%b %d, %Y",
    "MMMM D, YYYY": "%B %d, %Y",
    "MM/DD/YYYY": "%m/%d/%Y",
    "DD/MM/YYYY": "%d/%m/%Y",
}

TIME_FORMAT_MAP: dict[str, str] = {
    "h:mm A": "%I:%M %p",
    "HH:mm": "%H:%M",
    "HH:mm:ss": "%H:%M:%S",
    "h:mm:ss A": "%I:%M:%S %p",
}


def get_site_settings(db: Session) -> dict[str, str]:
    merged = dict(DEFAULT_SETTINGS)
    rows = db.query(SiteSetting).all()
    for r in rows:
        merged[r.key] = r.value
    return merged


def is_safe_url(value: str) -> bool:
    """Allow only root-relative paths or http(s) URLs (no javascript:, data:, etc.)."""
    if not value:
        return True
    v = value.strip()
    if v.startswith("/") and not v.startswith("//"):
        return True
    lower = v.lower()
    return lower.startswith("https://") or lower.startswith("http://")


def format_dt(
    dt: Optional[datetime.datetime],
    settings_map: dict[str, str],
    include_time: bool = True,
) -> str:
    if dt is None:
        return "—"
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=datetime.timezone.utc)
    tz_name = settings_map.get("site_timezone", "UTC")
    try:
        tz = ZoneInfo(tz_name)
    except Exception:
        tz = datetime.timezone.utc
    local_dt = dt.astimezone(tz)
    d_fmt = DATE_FORMAT_MAP.get(settings_map.get("date_format", "YYYY-MM-DD"), "%Y-%m-%d")
    if not include_time:
        return local_dt.strftime(d_fmt)
    t_fmt = TIME_FORMAT_MAP.get(settings_map.get("time_format", "h:mm A"), "%I:%M %p")
    return local_dt.strftime(f"{d_fmt} {t_fmt}")
