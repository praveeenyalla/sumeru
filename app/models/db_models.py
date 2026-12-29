import datetime
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text
from app.database import Base

def utc_now():
    return datetime.datetime.now(datetime.timezone.utc)

class AdvisoryRequest(Base):
    __tablename__ = "advisory_requests"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    ticket_id = Column(String(64), unique=True, index=True, nullable=False)
    executive_name = Column(String(255), nullable=False)
    corporate_email = Column(String(255), nullable=False, index=True)
    organization = Column(String(255), nullable=False)
    focus_practice = Column(String(100), nullable=False)
    mandate_scope = Column(Text, nullable=True)
    nda_requested = Column(Boolean, default=False)
    status = Column(String(50), default="DISPATCHED_PENDING_REVIEW")
    assigned_partner = Column(String(100), default="Senior Architecture Partner")
    response_sla_hours = Column(Integer, default=4)
    security_hash = Column(String(64), nullable=True)
    created_at = Column(DateTime, default=utc_now)

class PipelineExecution(Base):
    __tablename__ = "pipeline_executions"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    execution_id = Column(String(64), unique=True, index=True, nullable=False)
    query_text = Column(String(500), nullable=False)
    stage_reached = Column(Integer, default=7)
    pii_sanitized = Column(Boolean, default=True)
    knowledge_entities_matched = Column(Integer, default=14)
    rag_confidence_score = Column(String(10), default="99.4%")
    agent_consensus = Column(String(100), default="UNANIMOUS (4/4 AGENTS)")
    execution_time_ms = Column(Integer, default=142)
    created_at = Column(DateTime, default=utc_now)

class ContactInquiry(Base):
    __tablename__ = "contact_inquiries"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    full_name = Column(String(255), nullable=False)
    company = Column(String(255), nullable=False)
    business_email = Column(String(255), nullable=False, index=True)
    phone = Column(String(100), nullable=True)
    service_interested_in = Column(String(100), nullable=False)
    message = Column(Text, nullable=False)
    created_at = Column(DateTime, default=utc_now)


class AdminUser(Base):
    __tablename__ = "admin_users"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    username = Column(String(64), unique=True, index=True, nullable=False)
    display_name = Column(String(120), nullable=False, default="Administrator")
    role = Column(String(40), nullable=False, default="Administrator")
    password_hash = Column(String(256), nullable=False)
    is_active = Column(Boolean, default=True)
    last_login_at = Column(DateTime, nullable=True)
    last_login_ip = Column(String(64), nullable=True)
    created_at = Column(DateTime, default=utc_now)


class AdminLoginLog(Base):
    __tablename__ = "admin_login_logs"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    username_attempted = Column(String(100), nullable=False, index=True)
    success = Column(Boolean, default=False, nullable=False)
    ip_address = Column(String(64), nullable=True)
    user_agent = Column(String(300), nullable=True)
    note = Column(String(200), nullable=True)
    created_at = Column(DateTime, default=utc_now)


class SiteSetting(Base):
    __tablename__ = "site_settings"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    key = Column(String(100), unique=True, index=True, nullable=False)
    value = Column(Text, nullable=False, default="")
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)


class AdminPost(Base):
    __tablename__ = "admin_posts"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    title = Column(String(255), nullable=False)
    slug = Column(String(255), nullable=False, index=True)
    post_type = Column(String(32), nullable=False, default="post")  # post | page | portfolio | sap
    status = Column(String(32), nullable=False, default="draft")    # draft | published
    content = Column(Text, nullable=True)
    author = Column(String(64), nullable=False, default="admin")
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)


class JobListing(Base):
    """Future SAP and enterprise job openings (empty until real roles are added)."""
    __tablename__ = "job_listings"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    title = Column(String(255), nullable=False)
    department = Column(String(120), nullable=False, default="SAP Practice")
    sap_focus = Column(String(160), nullable=True)
    location = Column(String(160), nullable=False, default="Warrenville, IL / Hybrid")
    employment_type = Column(String(64), nullable=False, default="Full-time")
    summary = Column(Text, nullable=True)
    requirements = Column(Text, nullable=True)
    apply_contact = Column(String(255), nullable=True)
    status = Column(String(32), nullable=False, default="draft")  # draft | open | closed
    author = Column(String(64), nullable=False, default="admin")
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)


class AdminAuditLog(Base):
    """Security-relevant administrative action log (never stores passwords or hashes)."""
    __tablename__ = "admin_audit_logs"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    actor = Column(String(64), nullable=False, index=True)
    action = Column(String(100), nullable=False, index=True)
    target = Column(String(160), nullable=True)
    ip_address = Column(String(64), nullable=True)
    details = Column(String(300), nullable=True)
    created_at = Column(DateTime, default=utc_now)


class AdminUserProfile(Base):
    """Optional extended metadata for AdminUser without altering existing table schema."""
    __tablename__ = "admin_user_profiles"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(Integer, unique=True, index=True, nullable=False)
    email = Column(String(255), nullable=True)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)


class AdminPasswordOTP(Base):
    """Hashed one-time password records for admin password-change verification."""
    __tablename__ = "admin_password_otps"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    requested_by_id = Column(Integer, nullable=False, index=True)
    target_user_id = Column(Integer, nullable=False, index=True)
    destination_email = Column(String(255), nullable=False)
    code_hash = Column(String(128), nullable=False)
    attempts = Column(Integer, default=0, nullable=False)
    used = Column(Boolean, default=False, nullable=False)
    expires_at = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=utc_now)


class AdminPostMeta(Base):
    """Optional categories and tags for AdminPost without altering existing schema."""
    __tablename__ = "admin_post_meta"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    post_id = Column(Integer, unique=True, index=True, nullable=False)
    category = Column(String(100), nullable=False, default="Uncategorized")
    tags = Column(String(300), nullable=True, default="")
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)


class PageOverride(Base):
    """Safe, DB-backed content overrides for core corporate routes."""
    __tablename__ = "page_overrides"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    slug = Column(String(160), unique=True, index=True, nullable=False)
    meta_title = Column(String(255), nullable=True)
    meta_description = Column(String(400), nullable=True)
    headline = Column(String(255), nullable=True)
    subhead = Column(Text, nullable=True)
    overview = Column(Text, nullable=True)
    updated_by = Column(String(64), nullable=False, default="admin")
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)


class EmailRecipient(Base):
    """Managed list of recipient email addresses for inquiry reports and admin notifications."""
    __tablename__ = "email_recipients"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    label = Column(String(120), nullable=False, default="Representative")
    purpose = Column(String(40), nullable=False, default="inquiries")  # inquiries | otp | both
    is_active = Column(Boolean, default=True, nullable=False)
    added_by = Column(String(64), nullable=False, default="admin")
    created_at = Column(DateTime, default=utc_now)


class EmailDispatchLog(Base):
    """Audit log of every outbound email attempt (never stores plaintext OTPs or passwords)."""
    __tablename__ = "email_dispatch_logs"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    kind = Column(String(32), nullable=False, index=True)  # inquiry | otp | test
    reference_id = Column(String(64), nullable=True, index=True)
    recipient = Column(String(255), nullable=False, index=True)
    subject = Column(String(255), nullable=False)
    provider = Column(String(32), nullable=False, default="none")  # resend | smtp | none
    success = Column(Boolean, default=False, nullable=False)
    error_detail = Column(String(300), nullable=True)
    created_at = Column(DateTime, default=utc_now)
