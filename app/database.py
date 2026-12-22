import os
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from app.config import settings

# Ensure database path is resolved cleanly relative to repository root
db_url = settings.DATABASE_URL
if db_url.startswith("sqlite:///./"):
    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    db_file = os.path.join(base_dir, db_url.replace("sqlite:///./", ""))
    db_url = f"sqlite:///{db_file}"

engine = create_engine(
    db_url,
    connect_args={"check_same_thread": False},
    echo=False
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_db():
    import app.models.db_models  # noqa: F401
    Base.metadata.create_all(bind=engine)
    _seed_admin_defaults()


def hash_password(password: str, salt: str | None = None) -> str:
    import hashlib
    import secrets
    if salt is None:
        salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120_000)
    return f"{salt}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    import hmac
    if "$" not in stored_hash:
        return False
    salt, _ = stored_hash.split("$", 1)
    expected = hash_password(password, salt)
    return hmac.compare_digest(expected, stored_hash)


def _seed_admin_defaults():
    from app.models.db_models import AdminUser, SiteSetting, AdminPost
    db = SessionLocal()
    try:
        if not db.query(AdminUser).filter(AdminUser.username == "admin").first():
            default_pw = os.getenv("SUMERU_ADMIN_PASSWORD", "Jsz^%qE7tkuFS8BkG!")
            db.add(AdminUser(
                username="admin",
                display_name="Sumeru Admin",
                role="Administrator",
                password_hash=hash_password(default_pw),
                is_active=True
            ))

        defaults = {
            "under_construction": "false",
            "cache_version": "20261207-5",
            "site_title": "Sumeru Technologies LLC",
            "maintenance_message": "We are performing scheduled enterprise architecture updates. Please check back shortly."
        }
        for k, v in defaults.items():
            if not db.query(SiteSetting).filter(SiteSetting.key == k).first():
                db.add(SiteSetting(key=k, value=v))

        if db.query(AdminPost).count() == 0:
            db.add_all([
                AdminPost(title="Careers", slug="/careers", post_type="page", status="published", content="Join Sumeru Technologies across USA, Canada, UK, and India.", author="admin"),
                AdminPost(title="Home 2 — SAP Clean Core", slug="/", post_type="page", status="published", content="Primary SAP Clean Core and Sovereign AI enterprise homepage.", author="admin"),
                AdminPost(title="SAP S/4HANA Migration Playbook", slug="/solutions/sap", post_type="portfolio", status="published", content="Zero-modification Clean Core transition methodology.", author="admin"),
            ])

        db.commit()
    finally:
        db.close()
