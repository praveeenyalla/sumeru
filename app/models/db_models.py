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
    post_type = Column(String(32), nullable=False, default="post")  # post | page | portfolio
    status = Column(String(32), nullable=False, default="draft")    # draft | published
    content = Column(Text, nullable=True)
    author = Column(String(64), nullable=False, default="admin")
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)
