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


def hash_password(password: str, salt: str | None = None, iterations: int = 260_000) -> str:
    import hashlib
    import secrets
    if salt is None:
        salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), iterations)
    return f"pbkdf2${iterations}${salt}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    import hashlib
    import hmac
    if not stored_hash or "$" not in stored_hash:
        return False
    parts = stored_hash.split("$")
    if len(parts) == 4 and parts[0] == "pbkdf2":
        try:
            iterations = int(parts[1])
        except ValueError:
            return False
        salt = parts[2]
        dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), iterations)
        expected = f"pbkdf2${iterations}${salt}${dk.hex()}"
        return hmac.compare_digest(expected, stored_hash)
    if len(parts) == 2:
        # Backward-compatible verification for existing legacy salt$hex hashes
        salt = parts[0]
        dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120_000)
        expected = f"{salt}${dk.hex()}"
        return hmac.compare_digest(expected, stored_hash)
    return False


def validate_password_strength(password: str) -> tuple[bool, str]:
    """Validate password complexity without storing or logging the value."""
    if not password or len(password) < 12:
        return False, "Password must be at least 12 characters long."
    if len(password) > 128:
        return False, "Password must be 128 characters or fewer."
    if not any(c.islower() for c in password):
        return False, "Password must include at least one lowercase letter."
    if not any(c.isupper() for c in password):
        return False, "Password must include at least one uppercase letter."
    if not any(c.isdigit() for c in password):
        return False, "Password must include at least one number."
    if not any(not c.isalnum() for c in password):
        return False, "Password must include at least one symbol."
    return True, ""


def generate_secure_password(length: int = 20) -> str:
    """Generate a cryptographically strong random password meeting policy."""
    import secrets
    import string
    length = max(16, min(int(length), 64))
    lower = string.ascii_lowercase
    upper = string.ascii_uppercase
    digits = string.digits
    symbols = "!@#$%^&*()-_=+[]{}"
    alphabet = lower + upper + digits + symbols
    chars = [
        secrets.choice(lower),
        secrets.choice(upper),
        secrets.choice(digits),
        secrets.choice(symbols),
    ]
    chars.extend(secrets.choice(alphabet) for _ in range(length - len(chars)))
    secrets.SystemRandom().shuffle(chars)
    return "".join(chars)


def _seed_admin_defaults():
    from app.models.db_models import AdminUser, SiteSetting, AdminPost
    db = SessionLocal()
    try:
        # Never hardcode credentials or alter existing users.
        # Only bootstrap an admin account when SUMERU_ADMIN_PASSWORD is explicitly provided.
        env_pw = os.getenv("SUMERU_ADMIN_PASSWORD")
        if env_pw and not db.query(AdminUser).filter(AdminUser.username == "admin").first():
            ok, _ = validate_password_strength(env_pw)
            if ok:
                db.add(AdminUser(
                    username="admin",
                    display_name="Sumeru Admin",
                    role="Administrator",
                    password_hash=hash_password(env_pw),
                    is_active=True
                ))

        defaults = {
            "under_construction": "false",
            "cache_version": "20261207-5",
            "site_title": "Sumeru Technologies LLC",
            "site_tagline": "Official SAP Partner | Enterprise Technology, Consulting & IT Solutions",
            "site_logo": "/static/images/sumeru/SUMERU_New-mobile.png",
            "site_icon": "/static/images/sumeru/SUMERU_New-mobile.png",
            "site_language": "en-US",
            "site_timezone": "America/Chicago",
            "date_format": "YYYY-MM-DD",
            "time_format": "h:mm A",
            "sap_partner_note": "Sumeru Technologies is an official SAP partner supporting enterprise SAP initiatives and future SAP talent requirements.",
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
