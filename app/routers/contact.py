import datetime
import html
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.db_models import ContactInquiry, EmailDispatchLog, EmailRecipient
from app.services.email_otp import send_inquiry_email_detailed
from app.services.site_settings import get_site_settings

router = APIRouter(prefix="/contact", tags=["Contact Inquiries"])

class ContactInquiryRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=200, description="Full name of client")
    company: str = Field(..., min_length=2, max_length=200, description="Company name")
    business_email: EmailStr = Field(..., max_length=255, description="Business email address")
    phone: Optional[str] = Field(None, max_length=50, description="Contact phone number")
    service_interested_in: str = Field(..., min_length=2, max_length=100, description="Practice or service category")
    message: str = Field(..., min_length=5, max_length=5000, description="Scope of mandate or inquiry details")

class ContactInquiryResponse(BaseModel):
    status: str
    reference_id: str
    message: str
    received_at: str
    email_notified: bool = False
    recipients_count: int = 0
    sent_count: int = 0

@router.post("/submit", response_model=ContactInquiryResponse)
async def submit_inquiry(req: ContactInquiryRequest, db: Session = Depends(get_db)):
    """Receives corporate client inquiries, sanitizes inputs against XSS, and persists them securely."""
    clean_name = html.escape(req.full_name.strip())
    clean_company = html.escape(req.company.strip())
    clean_message = html.escape(req.message.strip())
    clean_service = html.escape(req.service_interested_in.strip())
    clean_phone = html.escape(req.phone.strip()) if req.phone else None

    if not clean_name or not clean_company or not clean_message:
        raise HTTPException(status_code=400, detail="Please complete all required fields.")

    s_map = get_site_settings(db)
    allowed_services = [
        line.strip()
        for line in s_map.get("contact_service_options", "").splitlines()
        if line.strip()
    ]
    raw_service = req.service_interested_in.strip()
    if allowed_services and raw_service not in allowed_services:
        raise HTTPException(status_code=400, detail="Please select a valid service option.")

    now_utc = datetime.datetime.now(datetime.timezone.utc)
    inquiry = ContactInquiry(
        full_name=clean_name,
        company=clean_company,
        business_email=str(req.business_email).strip().lower(),
        phone=clean_phone,
        service_interested_in=clean_service,
        message=clean_message,
        created_at=now_utc
    )
    db.add(inquiry)
    db.commit()
    db.refresh(inquiry)

    ref_id = f"SUM-{datetime.date.today().year}-{inquiry.id:04d}"
    primary_recipient = (
        (s_map.get("public_contact_email") or "").strip()
        or (s_map.get("admin_email") or "").strip()
        or "HR@sumerutechnologies.com"
    )
    extra_rows = (
        db.query(EmailRecipient)
        .filter(
            EmailRecipient.is_active == True,
            EmailRecipient.purpose.in_(("inquiries", "both")),
        )
        .all()
    )
    recipients: list[str] = []
    seen_lower: set[str] = set()
    for addr in [primary_recipient] + [r.email.strip() for r in extra_rows]:
        if addr and addr.lower() not in seen_lower:
            seen_lower.add(addr.lower())
            recipients.append(addr)

    site_title = s_map.get("site_title", "Sumeru Technologies LLC")
    subject = f"[{ref_id}] New Inquiry from {req.full_name.strip()} ({req.company.strip()}) — {raw_service}"
    sent_count = 0
    for recipient in recipients:
        ok, provider, detail = send_inquiry_email_detailed(
            to_email=recipient,
            reference_id=ref_id,
            full_name=req.full_name.strip(),
            company=req.company.strip(),
            business_email=str(req.business_email).strip().lower(),
            phone=req.phone.strip() if req.phone else None,
            service_interested_in=raw_service,
            message=req.message.strip(),
            site_title=site_title,
        )
        if ok:
            sent_count += 1
        db.add(EmailDispatchLog(
            kind="inquiry",
            reference_id=ref_id,
            recipient=recipient[:255],
            subject=subject[:255],
            provider=provider[:32],
            success=ok,
            error_detail=(None if ok else (detail or "")[:300]),
        ))
    db.commit()

    sla_note = s_map.get("contact_sla_note", "").strip()
    resp_msg = f"Thank you for contacting Sumeru Technologies. {sla_note}" if sla_note else (
        "Thank you for contacting Sumeru Technologies. An enterprise engagement partner will review your inquiry within 1 business day."
    )

    return ContactInquiryResponse(
        status="SUCCESS",
        reference_id=ref_id,
        message=resp_msg,
        received_at=now_utc.isoformat(),
        email_notified=sent_count > 0,
        recipients_count=len(recipients),
        sent_count=sent_count,
    )
