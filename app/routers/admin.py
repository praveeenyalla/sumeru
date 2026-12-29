import datetime
import hashlib
import hmac
import os
import re
import secrets
from typing import Optional
from urllib.parse import quote_plus

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.database import (
    generate_secure_password,
    get_db,
    hash_password,
    validate_password_strength,
    verify_password,
)
from app.models.db_models import (
    AdminAuditLog,
    AdminLoginLog,
    AdminPasswordOTP,
    AdminPost,
    AdminPostMeta,
    AdminUser,
    AdminUserProfile,
    AdvisoryRequest,
    ContactInquiry,
    EmailDispatchLog,
    EmailRecipient,
    JobListing,
    PageOverride,
    SiteSetting,
    utc_now,
)
from app.services.corporate_content import PAGES_DATA
from app.services.email_otp import get_smtp_status, send_email_detailed, send_otp_email
from app.services.site_settings import (
    DATE_FORMAT_MAP,
    LANGUAGE_CHOICES,
    TIME_FORMAT_MAP,
    TIMEZONE_CHOICES,
    format_dt,
    get_site_settings,
    is_safe_url,
)

router = APIRouter(prefix="/admin", tags=["Admin Console"])

templates_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "templates"))
templates = Jinja2Templates(directory=templates_dir)

SESSION_COOKIE = "sumeru_admin_session"
SESSION_MAX_AGE_SECONDS = 60 * 60 * 12  # 12 hours

# Never hardcode a predictable secret key; read from environment or generate per-process CSPRNG key.
_SECRET_KEY = os.getenv("SUMERU_ADMIN_SECRET") or secrets.token_hex(32)

IMAGE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "static", "images", "content"))
VIDEO_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "static", "video"))
ALLOWED_IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".svg", ".webp", ".avif", ".gif", ".ico"}
ALLOWED_VIDEO_EXTS = {".mp4", ".webm"}
ALLOWED_UPLOAD_EXTS = ALLOWED_IMAGE_EXTS | ALLOWED_VIDEO_EXTS
MAX_UPLOAD_BYTES = 25 * 1024 * 1024  # 25 MB

ALLOWED_ROLES = {"Administrator", "Editor"}
ALLOWED_POST_TYPES = {"post", "page", "portfolio", "sap"}
ALLOWED_POST_STATUSES = {"draft", "published"}
ALLOWED_JOB_STATUSES = {"draft", "open", "closed"}
ALLOWED_EMP_TYPES = {"Full-time", "Contract", "Part-time", "Hybrid", "Remote"}
ALLOWED_LANG_CODES = {code for code, _ in LANGUAGE_CHOICES}
ALLOWED_TIMEZONES = set(TIMEZONE_CHOICES)
ALLOWED_THEMES = {"light", "dark"}
OTP_TTL_MINUTES = 10
OTP_MAX_ATTEMPTS = 5
OTP_REQUEST_COOLDOWN_SECONDS = 60
OTP_MAX_REQUESTS_PER_HOUR = 5
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _hash_otp(code: str) -> str:
    return hmac.new(_SECRET_KEY.encode("utf-8"), f"otp:{code}".encode("utf-8"), hashlib.sha256).hexdigest()


def _get_user_email(db: Session, user_id: int, fallback: str = "") -> str:
    prof = db.query(AdminUserProfile).filter(AdminUserProfile.user_id == user_id).first()
    if prof and prof.email:
        return prof.email
    return fallback


def _sign_session(username: str) -> str:
    ts = str(int(datetime.datetime.now(datetime.timezone.utc).timestamp()))
    nonce = secrets.token_hex(8)
    payload = f"{username}|{ts}|{nonce}"
    sig = hmac.new(_SECRET_KEY.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{payload}|{sig}"


def verify_session_cookie(cookie_val: Optional[str]) -> Optional[str]:
    if not cookie_val:
        return None
    parts = cookie_val.split("|")
    if len(parts) != 4:
        return None
    username, ts_str, nonce, sig = parts
    if not username or not ts_str or not nonce:
        return None
    payload = f"{username}|{ts_str}|{nonce}"
    expected = hmac.new(_SECRET_KEY.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(sig, expected):
        return None
    try:
        issued_ts = int(ts_str)
    except ValueError:
        return None
    now_ts = int(datetime.datetime.now(datetime.timezone.utc).timestamp())
    if issued_ts > now_ts + 60 or (now_ts - issued_ts) > SESSION_MAX_AGE_SECONDS:
        return None
    return username


def generate_csrf_token(cookie_val: Optional[str]) -> str:
    if not cookie_val:
        return ""
    return hmac.new(
        _SECRET_KEY.encode("utf-8"),
        f"csrf:{cookie_val}".encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def verify_csrf(request: Request, submitted_token: str) -> bool:
    cookie_val = request.cookies.get(SESSION_COOKIE)
    if not cookie_val or not submitted_token:
        return False
    expected = generate_csrf_token(cookie_val)
    return hmac.compare_digest(expected, submitted_token)


def _require_csrf(request: Request, csrf_token: str):
    if not verify_csrf(request, csrf_token):
        raise HTTPException(status_code=403, detail="Invalid or missing CSRF token.")


def get_current_admin(request: Request, db: Session) -> Optional[AdminUser]:
    username = verify_session_cookie(request.cookies.get(SESSION_COOKIE))
    if not username:
        return None
    return (
        db.query(AdminUser)
        .filter(AdminUser.username == username, AdminUser.is_active == True)
        .first()
    )


def _is_administrator(user: AdminUser) -> bool:
    return user.role == "Administrator"


def get_settings_map(db: Session) -> dict[str, str]:
    return get_site_settings(db)


def _set_setting(db: Session, key: str, value: str):
    row = db.query(SiteSetting).filter(SiteSetting.key == key).first()
    if row:
        row.value = value
    else:
        db.add(SiteSetting(key=key, value=value))
    db.commit()


def _log_audit(db: Session, actor: str, action: str, request: Request, target: str = "", details: str = ""):
    ip = request.client.host if request.client else "unknown"
    db.add(
        AdminAuditLog(
            actor=actor,
            action=action[:100],
            target=target[:160],
            ip_address=ip[:64],
            details=details[:300],
        )
    )
    db.commit()


def _slugify(title: str, explicit_slug: str = "") -> str:
    raw = (explicit_slug or "").strip() or title.strip()
    raw = raw.lstrip("/")
    cleaned = re.sub(r"[^a-zA-Z0-9/-]+", "-", raw.lower()).strip("-/")
    cleaned = re.sub(r"-{2,}", "-", cleaned)
    return "/" + cleaned if cleaned else "/untitled"


def _list_media_files() -> tuple[list[dict], list[dict]]:
    images: list[dict] = []
    videos: list[dict] = []
    if os.path.exists(IMAGE_DIR):
        for fname in sorted(os.listdir(IMAGE_DIR)):
            fpath = os.path.join(IMAGE_DIR, fname)
            ext = os.path.splitext(fname)[1].lower()
            if os.path.isfile(fpath) and ext in ALLOWED_IMAGE_EXTS:
                mtime = datetime.datetime.fromtimestamp(os.path.getmtime(fpath), tz=datetime.timezone.utc)
                images.append({
                    "name": fname,
                    "kind": "image",
                    "url": f"/static/images/content/{fname}",
                    "kb": round(os.path.getsize(fpath) / 1024, 1),
                    "ext": ext.lstrip(".").upper(),
                    "mtime": mtime,
                    "month": mtime.strftime("%Y-%m"),
                })
    if os.path.exists(VIDEO_DIR):
        for fname in sorted(os.listdir(VIDEO_DIR)):
            fpath = os.path.join(VIDEO_DIR, fname)
            ext = os.path.splitext(fname)[1].lower()
            if os.path.isfile(fpath) and ext in ALLOWED_VIDEO_EXTS:
                mtime = datetime.datetime.fromtimestamp(os.path.getmtime(fpath), tz=datetime.timezone.utc)
                videos.append({
                    "name": fname,
                    "kind": "video",
                    "url": f"/static/video/{fname}",
                    "mb": round(os.path.getsize(fpath) / (1024 * 1024), 2),
                    "kb": round(os.path.getsize(fpath) / 1024, 1),
                    "ext": ext.lstrip(".").upper(),
                    "mtime": mtime,
                    "month": mtime.strftime("%Y-%m"),
                })
    return images, videos


def _common_ctx(request: Request, db: Session, admin: AdminUser, active_tab: str) -> dict:
    s_map = get_settings_map(db)
    csrf_token = generate_csrf_token(request.cookies.get(SESSION_COOKIE))
    return {
        "request": request,
        "admin": admin,
        "is_administrator": _is_administrator(admin),
        "active_tab": active_tab,
        "csrf_token": csrf_token,
        "settings": s_map,
        "under_construction": s_map.get("under_construction", "false") == "true",
        "cache_version": s_map.get("cache_version", "20261222-13"),
        "site_title": s_map.get("site_title", "Sumeru Technologies LLC"),
        "site_tagline": s_map.get("site_tagline", ""),
        "site_logo": s_map.get("site_logo", "/static/images/sumeru/SUMERU_New-mobile.png"),
        "site_icon": s_map.get("site_icon", "/static/images/sumeru/SUMERU_New-mobile.png"),
        "maintenance_message": s_map.get("maintenance_message", ""),
        "fmt_dt": lambda dt, inc=True: format_dt(dt, s_map, inc),
        "notice": request.query_params.get("notice"),
        "error": request.query_params.get("error"),
    }


def _redirect(path: str, notice: str = "", error: str = "") -> RedirectResponse:
    if notice:
        return RedirectResponse(url=f"{path}?notice={quote_plus(notice)}", status_code=303)
    if error:
        return RedirectResponse(url=f"{path}?error={quote_plus(error)}", status_code=303)
    return RedirectResponse(url=path, status_code=303)


def _safe_referer_path(request: Request, fallback: str = "/admin") -> str:
    ref = request.headers.get("referer") or ""
    if "/admin" in ref:
        idx = ref.find("/admin")
        candidate = ref[idx:].split("?")[0].split("#")[0]
        if candidate.startswith("/admin"):
            return candidate
    return fallback


# ---------------- AUTH ----------------
@router.get("/login", response_class=HTMLResponse)
async def admin_login_page(request: Request, db: Session = Depends(get_db)):
    if get_current_admin(request, db):
        return RedirectResponse(url="/admin", status_code=303)
    s_map = get_settings_map(db)
    return templates.TemplateResponse(
        request=request,
        name="admin/login.html",
        context={
            "error": None,
            "site_title": s_map.get("site_title", "Sumeru Technologies LLC"),
            "site_logo": s_map.get("site_logo", "/static/images/sumeru/SUMERU_New-mobile.png"),
            "site_icon": s_map.get("site_icon", "/static/images/sumeru/SUMERU_New-mobile.png"),
        },
    )


@router.post("/login")
async def admin_login_submit(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    ip = request.client.host if request.client else "unknown"
    ua = (request.headers.get("user-agent") or "unknown")[:280]
    uname = username.strip()
    s_map = get_settings_map(db)

    user = db.query(AdminUser).filter(AdminUser.username == uname, AdminUser.is_active == True).first()
    if not user or not verify_password(password, user.password_hash):
        db.add(AdminLoginLog(
            username_attempted=uname[:100],
            success=False,
            ip_address=ip[:64],
            user_agent=ua,
            note="Invalid username or password",
        ))
        db.commit()
        return templates.TemplateResponse(
            request=request,
            name="admin/login.html",
            context={
                "error": "Invalid admin ID or password. This attempt has been logged.",
                "site_title": s_map.get("site_title", "Sumeru Technologies LLC"),
                "site_logo": s_map.get("site_logo", "/static/images/sumeru/SUMERU_New-mobile.png"),
                "site_icon": s_map.get("site_icon", "/static/images/sumeru/SUMERU_New-mobile.png"),
            },
            status_code=401,
        )

    user.last_login_at = utc_now()
    user.last_login_ip = ip[:64]
    db.add(AdminLoginLog(
        username_attempted=user.username,
        success=True,
        ip_address=ip[:64],
        user_agent=ua,
        note=f"Authenticated as {user.role}",
    ))
    db.commit()

    is_https = request.url.scheme == "https" or request.headers.get("x-forwarded-proto") == "https"
    resp = RedirectResponse(url="/admin", status_code=303)
    resp.set_cookie(
        key=SESSION_COOKIE,
        value=_sign_session(user.username),
        httponly=True,
        samesite="lax",
        secure=is_https,
        max_age=SESSION_MAX_AGE_SECONDS,
    )
    return resp


@router.get("/logout")
async def admin_logout():
    resp = RedirectResponse(url="/admin/login", status_code=303)
    resp.delete_cookie(SESSION_COOKIE)
    return resp


# ---------------- DASHBOARD ----------------
@router.get("", response_class=HTMLResponse)
@router.get("/", response_class=HTMLResponse)
async def admin_dashboard(request: Request, db: Session = Depends(get_db)):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)

    contacts_count = db.query(ContactInquiry).count()
    advisory_count = db.query(AdvisoryRequest).count()
    posts_count = db.query(AdminPost).count()
    sap_posts_count = db.query(AdminPost).filter(AdminPost.post_type == "sap").count()
    open_jobs_count = db.query(JobListing).filter(JobListing.status == "open").count()
    total_jobs_count = db.query(JobListing).count()
    recent_posts = db.query(AdminPost).order_by(AdminPost.updated_at.desc()).limit(6).all()
    recent_logins = db.query(AdminLoginLog).order_by(AdminLoginLog.created_at.desc()).limit(6).all()
    recent_audits = db.query(AdminAuditLog).order_by(AdminAuditLog.created_at.desc()).limit(6).all()

    images, videos = _list_media_files()
    media_count = len(images) + len(videos)

    ctx = _common_ctx(request, db, admin, "dashboard")
    ctx.update({
        "contacts_count": contacts_count,
        "advisory_count": advisory_count,
        "posts_count": posts_count,
        "sap_posts_count": sap_posts_count,
        "open_jobs_count": open_jobs_count,
        "total_jobs_count": total_jobs_count,
        "media_count": media_count,
        "image_count": len(images),
        "video_count": len(videos),
        "recent_posts": recent_posts,
        "recent_logins": recent_logins,
        "recent_audits": recent_audits,
        "now_utc": datetime.datetime.now(datetime.timezone.utc),
    })
    return templates.TemplateResponse(request=request, name="admin/dashboard.html", context=ctx)


def _set_post_meta(db: Session, post_id: int, category: str, tags: str):
    cat = (category or "").strip()[:100] or "Uncategorized"
    tgs = (tags or "").strip()[:300]
    row = db.query(AdminPostMeta).filter(AdminPostMeta.post_id == post_id).first()
    if row:
        row.category = cat
        row.tags = tgs
    else:
        db.add(AdminPostMeta(post_id=post_id, category=cat, tags=tgs))
    db.commit()


# ---------------- CONTENT MANAGEMENT (POSTS / PAGES / SAP / PORTFOLIO) ----------------
@router.post("/quick-draft")
async def admin_quick_draft(
    request: Request,
    title: str = Form(...),
    content: str = Form(""),
    post_type: str = Form("post"),
    slug: str = Form(""),
    status: str = Form("draft"),
    category: str = Form("Uncategorized"),
    tags: str = Form(""),
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)
    _require_csrf(request, csrf_token)

    clean_title = title.strip()
    if not clean_title:
        return _redirect("/admin/posts", error="Title is required.")
    ptype = post_type if post_type in ALLOWED_POST_TYPES else "post"
    pstatus = status if status in ALLOWED_POST_STATUSES else "draft"
    final_slug = _slugify(clean_title, slug)

    post = AdminPost(
        title=clean_title[:255],
        slug=final_slug[:255],
        post_type=ptype,
        status=pstatus,
        content=content.strip(),
        author=admin.username,
    )
    db.add(post)
    db.commit()
    _set_post_meta(db, post.id, category, tags)
    _log_audit(db, admin.username, "content.create", request, target=final_slug, details=f"Created {ptype} ({pstatus})")
    target = _safe_referer_path(request, "/admin/posts")
    return _redirect(target, notice="Content saved.")


@router.get("/posts", response_class=HTMLResponse)
async def admin_posts(
    request: Request,
    filter_type: str = "all",
    q: str = "",
    category: str = "all",
    month: str = "all",
    db: Session = Depends(get_db),
):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)

    all_posts = db.query(AdminPost).order_by(AdminPost.updated_at.desc()).all()
    meta_rows = {m.post_id: m for m in db.query(AdminPostMeta).all()}

    categories = sorted({(meta_rows[p.id].category if p.id in meta_rows else "Uncategorized") for p in all_posts})
    months = sorted({p.updated_at.strftime("%Y-%m") for p in all_posts if p.updated_at}, reverse=True)

    filtered = []
    q_low = q.strip().lower()
    for p in all_posts:
        if filter_type in ALLOWED_POST_TYPES and p.post_type != filter_type:
            continue
        meta = meta_rows.get(p.id)
        p_cat = meta.category if meta else "Uncategorized"
        p_tags = meta.tags if meta else ""
        p_month = p.updated_at.strftime("%Y-%m") if p.updated_at else ""
        if category != "all" and p_cat != category:
            continue
        if month != "all" and p_month != month:
            continue
        if q_low and not (
            q_low in p.title.lower()
            or q_low in p.slug.lower()
            or q_low in (p.content or "").lower()
            or q_low in p_tags.lower()
        ):
            continue
        filtered.append({
            "id": p.id,
            "title": p.title,
            "slug": p.slug,
            "post_type": p.post_type,
            "status": p.status,
            "author": p.author,
            "updated_at": p.updated_at,
            "category": p_cat,
            "tags": p_tags,
        })

    if filter_type not in ALLOWED_POST_TYPES:
        filter_type = "all"

    ctx = _common_ctx(request, db, admin, "posts")
    ctx.update({
        "posts": filtered,
        "filter_type": filter_type,
        "q": q.strip(),
        "category_filter": category,
        "month_filter": month,
        "categories": categories,
        "months": months,
    })
    return templates.TemplateResponse(request=request, name="admin/posts.html", context=ctx)


@router.post("/posts/bulk")
async def admin_posts_bulk(
    request: Request,
    bulk_action: str = Form(...),
    post_ids: list[int] = Form(default=[]),
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)
    _require_csrf(request, csrf_token)
    if not post_ids:
        return _redirect("/admin/posts", error="Select at least one post.")
    if bulk_action not in {"publish", "draft", "delete"}:
        return _redirect("/admin/posts", error="Invalid bulk action.")

    count = 0
    for pid in post_ids:
        p = db.query(AdminPost).filter(AdminPost.id == pid).first()
        if not p:
            continue
        if bulk_action == "publish":
            p.status = "published"
        elif bulk_action == "draft":
            p.status = "draft"
        elif bulk_action == "delete":
            db.query(AdminPostMeta).filter(AdminPostMeta.post_id == p.id).delete()
            db.delete(p)
        count += 1
    db.commit()
    _log_audit(db, admin.username, f"content.bulk.{bulk_action}", request, target=f"{count} items")
    return _redirect("/admin/posts", notice=f"Applied '{bulk_action}' to {count} item(s).")


@router.get("/posts/{post_id}/edit", response_class=HTMLResponse)
async def admin_edit_post_page(post_id: int, request: Request, db: Session = Depends(get_db)):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)

    post = db.query(AdminPost).filter(AdminPost.id == post_id).first()
    if not post:
        return _redirect("/admin/posts", error="Content item not found.")
    meta = db.query(AdminPostMeta).filter(AdminPostMeta.post_id == post.id).first()
    ctx = _common_ctx(request, db, admin, "posts")
    ctx.update({
        "post": post,
        "post_category": meta.category if meta else "Uncategorized",
        "post_tags": meta.tags if meta else "",
    })
    return templates.TemplateResponse(request=request, name="admin/post_edit.html", context=ctx)


@router.post("/posts/{post_id}/edit")
async def admin_edit_post_submit(
    post_id: int,
    request: Request,
    title: str = Form(...),
    slug: str = Form(""),
    post_type: str = Form("post"),
    status: str = Form("draft"),
    category: str = Form("Uncategorized"),
    tags: str = Form(""),
    content: str = Form(""),
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)
    _require_csrf(request, csrf_token)

    post = db.query(AdminPost).filter(AdminPost.id == post_id).first()
    if not post:
        return _redirect("/admin/posts", error="Content item not found.")

    clean_title = title.strip()
    if not clean_title:
        return _redirect(f"/admin/posts/{post_id}/edit", error="Title is required.")

    post.title = clean_title[:255]
    post.slug = _slugify(clean_title, slug)[:255]
    post.post_type = post_type if post_type in ALLOWED_POST_TYPES else post.post_type
    post.status = status if status in ALLOWED_POST_STATUSES else post.status
    post.content = content.strip()
    db.commit()
    _set_post_meta(db, post.id, category, tags)
    _log_audit(db, admin.username, "content.update", request, target=post.slug, details=f"Updated {post.post_type} ({post.status})")
    return _redirect("/admin/posts", notice="Content updated.")


@router.post("/posts/{post_id}/toggle")
async def admin_toggle_post(
    post_id: int,
    request: Request,
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)
    _require_csrf(request, csrf_token)

    post = db.query(AdminPost).filter(AdminPost.id == post_id).first()
    if post:
        post.status = "published" if post.status == "draft" else "draft"
        db.commit()
        _log_audit(db, admin.username, "content.toggle", request, target=post.slug, details=f"Status set to {post.status}")
    return _redirect("/admin/posts", notice="Post status updated.")


@router.post("/posts/{post_id}/delete")
async def admin_delete_post(
    post_id: int,
    request: Request,
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)
    _require_csrf(request, csrf_token)

    post = db.query(AdminPost).filter(AdminPost.id == post_id).first()
    if post:
        slug = post.slug
        db.delete(post)
        db.commit()
        _log_audit(db, admin.username, "content.delete", request, target=slug, details="Deleted content item")
    return _redirect("/admin/posts", notice="Post deleted.")


# ---------------- FUTURE SAP & ENTERPRISE JOB LISTINGS ----------------
@router.get("/jobs", response_class=HTMLResponse)
async def admin_jobs(request: Request, db: Session = Depends(get_db)):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)

    jobs = db.query(JobListing).order_by(JobListing.updated_at.desc()).all()
    ctx = _common_ctx(request, db, admin, "jobs")
    ctx.update({"jobs": jobs, "emp_types": sorted(ALLOWED_EMP_TYPES)})
    return templates.TemplateResponse(request=request, name="admin/jobs.html", context=ctx)


@router.post("/jobs/create")
async def admin_jobs_create(
    request: Request,
    title: str = Form(...),
    department: str = Form("SAP Practice"),
    sap_focus: str = Form(""),
    location: str = Form("Warrenville, IL / Hybrid"),
    employment_type: str = Form("Full-time"),
    summary: str = Form(""),
    requirements: str = Form(""),
    apply_contact: str = Form("HR@sumerutechnologies.com"),
    status: str = Form("draft"),
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)
    _require_csrf(request, csrf_token)

    clean_title = title.strip()
    if not clean_title:
        return _redirect("/admin/jobs", error="Role title is required.")

    jstatus = status if status in ALLOWED_JOB_STATUSES else "draft"
    emp = employment_type if employment_type in ALLOWED_EMP_TYPES else "Full-time"

    db.add(JobListing(
        title=clean_title[:255],
        department=department.strip()[:120] or "SAP Practice",
        sap_focus=sap_focus.strip()[:160],
        location=location.strip()[:160] or "Warrenville, IL / Hybrid",
        employment_type=emp,
        summary=summary.strip(),
        requirements=requirements.strip(),
        apply_contact=apply_contact.strip()[:255],
        status=jstatus,
        author=admin.username,
    ))
    db.commit()
    _log_audit(db, admin.username, "job.create", request, target=clean_title, details=f"Status: {jstatus}")
    return _redirect("/admin/jobs", notice="Job listing saved.")


@router.get("/jobs/{job_id}/edit", response_class=HTMLResponse)
async def admin_edit_job_page(job_id: int, request: Request, db: Session = Depends(get_db)):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)

    job = db.query(JobListing).filter(JobListing.id == job_id).first()
    if not job:
        return _redirect("/admin/jobs", error="Job listing not found.")
    ctx = _common_ctx(request, db, admin, "jobs")
    ctx.update({"job": job, "emp_types": sorted(ALLOWED_EMP_TYPES)})
    return templates.TemplateResponse(request=request, name="admin/job_edit.html", context=ctx)


@router.post("/jobs/{job_id}/edit")
async def admin_edit_job_submit(
    job_id: int,
    request: Request,
    title: str = Form(...),
    department: str = Form("SAP Practice"),
    sap_focus: str = Form(""),
    location: str = Form("Warrenville, IL / Hybrid"),
    employment_type: str = Form("Full-time"),
    summary: str = Form(""),
    requirements: str = Form(""),
    apply_contact: str = Form("HR@sumerutechnologies.com"),
    status: str = Form("draft"),
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)
    _require_csrf(request, csrf_token)

    job = db.query(JobListing).filter(JobListing.id == job_id).first()
    if not job:
        return _redirect("/admin/jobs", error="Job listing not found.")

    clean_title = title.strip()
    if not clean_title:
        return _redirect(f"/admin/jobs/{job_id}/edit", error="Role title is required.")

    job.title = clean_title[:255]
    job.department = department.strip()[:120] or "SAP Practice"
    job.sap_focus = sap_focus.strip()[:160]
    job.location = location.strip()[:160] or "Warrenville, IL / Hybrid"
    job.employment_type = employment_type if employment_type in ALLOWED_EMP_TYPES else job.employment_type
    job.summary = summary.strip()
    job.requirements = requirements.strip()
    job.apply_contact = apply_contact.strip()[:255]
    job.status = status if status in ALLOWED_JOB_STATUSES else job.status
    db.commit()
    _log_audit(db, admin.username, "job.update", request, target=job.title, details=f"Status: {job.status}")
    return _redirect("/admin/jobs", notice="Job listing updated.")


@router.post("/jobs/{job_id}/status")
async def admin_job_status(
    job_id: int,
    request: Request,
    new_status: str = Form(...),
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)
    _require_csrf(request, csrf_token)

    if new_status not in ALLOWED_JOB_STATUSES:
        return _redirect("/admin/jobs", error="Invalid status.")
    job = db.query(JobListing).filter(JobListing.id == job_id).first()
    if job:
        job.status = new_status
        db.commit()
        _log_audit(db, admin.username, "job.status", request, target=job.title, details=f"Status -> {new_status}")
    return _redirect("/admin/jobs", notice="Job status updated.")


@router.post("/jobs/{job_id}/delete")
async def admin_job_delete(
    job_id: int,
    request: Request,
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)
    _require_csrf(request, csrf_token)

    job = db.query(JobListing).filter(JobListing.id == job_id).first()
    if job:
        title = job.title
        db.delete(job)
        db.commit()
        _log_audit(db, admin.username, "job.delete", request, target=title, details="Deleted job listing")
    return _redirect("/admin/jobs", notice="Job listing deleted.")


# ---------------- PAGES (Searchable, Paginated, Add Page) ----------------
CORE_SITE_PAGES = [
    {"id": None, "title": "Homepage (Full-Screen Video & SAP Partner)", "slug": "/", "status": "published", "source": "core", "author": "system"},
    {"id": None, "title": "About Sumeru (Est. 1994)", "slug": "/about", "status": "published", "source": "core", "author": "system"},
    {"id": None, "title": "Services Overview", "slug": "/services", "status": "published", "source": "core", "author": "system"},
    {"id": None, "title": "Consulting & Advisory", "slug": "/services/consulting", "status": "published", "source": "core", "author": "system"},
    {"id": None, "title": "Enterprise Solutions", "slug": "/services/enterprise-solutions", "status": "published", "source": "core", "author": "system"},
    {"id": None, "title": "Information Management", "slug": "/services/information-management", "status": "published", "source": "core", "author": "system"},
    {"id": None, "title": "Outsourcing Services", "slug": "/services/outsourcing", "status": "published", "source": "core", "author": "system"},
    {"id": None, "title": "Professional Services", "slug": "/services/professional-services", "status": "published", "source": "core", "author": "system"},
    {"id": None, "title": "SAP Practice & Partner Hub", "slug": "/solutions/sap", "status": "published", "source": "core", "author": "system"},
    {"id": None, "title": "Business Intelligence", "slug": "/solutions/business-intelligence", "status": "published", "source": "core", "author": "system"},
    {"id": None, "title": "Information Security", "slug": "/solutions/information-security", "status": "published", "source": "core", "author": "system"},
    {"id": None, "title": "Industries Overview", "slug": "/industries", "status": "published", "source": "core", "author": "system"},
    {"id": None, "title": "Healthcare", "slug": "/industries/healthcare", "status": "published", "source": "core", "author": "system"},
    {"id": None, "title": "Oil & Gas", "slug": "/industries/oil-gas", "status": "published", "source": "core", "author": "system"},
    {"id": None, "title": "Manufacturing", "slug": "/industries/manufacturing", "status": "published", "source": "core", "author": "system"},
    {"id": None, "title": "Education", "slug": "/industries/education", "status": "published", "source": "core", "author": "system"},
    {"id": None, "title": "Textile & Apparel", "slug": "/industries/textile-apparel", "status": "published", "source": "core", "author": "system"},
    {"id": None, "title": "Logistics", "slug": "/industries/logistics", "status": "published", "source": "core", "author": "system"},
    {"id": None, "title": "Enterprise Resources & Insights", "slug": "/resources", "status": "published", "source": "core", "author": "system"},
    {"id": None, "title": "Company Overview", "slug": "/company", "status": "published", "source": "core", "author": "system"},
    {"id": None, "title": "Leadership & Team", "slug": "/company/team", "status": "published", "source": "core", "author": "system"},
    {"id": None, "title": "Technology Partners", "slug": "/company/partners", "status": "published", "source": "core", "author": "system"},
    {"id": None, "title": "Quality Credo", "slug": "/company/quality", "status": "published", "source": "core", "author": "system"},
    {"id": None, "title": "Careers @ Sumeru (Dynamic Job Listings)", "slug": "/careers", "status": "published", "source": "core", "author": "system"},
    {"id": None, "title": "Contact & Global Offices", "slug": "/contact", "status": "published", "source": "core", "author": "system"},
]


@router.get("/pages", response_class=HTMLResponse)
async def admin_pages(
    request: Request,
    q: str = "",
    status: str = "all",
    page: int = 1,
    per_page: int = 10,
    db: Session = Depends(get_db),
):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)

    db_pages = db.query(AdminPost).filter(AdminPost.post_type == "page").order_by(AdminPost.updated_at.desc()).all()
    combined = [
        {
            "id": p.id,
            "title": p.title,
            "slug": p.slug,
            "status": p.status,
            "source": "db",
            "author": p.author,
        }
        for p in db_pages
    ] + list(CORE_SITE_PAGES)

    query_text = q.strip().lower()
    if query_text:
        combined = [
            pg for pg in combined
            if query_text in pg["title"].lower() or query_text in pg["slug"].lower()
        ]
    if status in ALLOWED_POST_STATUSES:
        combined = [pg for pg in combined if pg["status"] == status]
    else:
        status = "all"

    per_page = max(5, min(int(per_page), 50))
    total = len(combined)
    total_pages = max(1, (total + per_page - 1) // per_page)
    page = max(1, min(int(page), total_pages))
    start = (page - 1) * per_page
    page_items = combined[start:start + per_page]

    ctx = _common_ctx(request, db, admin, "pages")
    ctx.update({
        "site_pages": page_items,
        "total_pages_count": total,
        "q": q.strip(),
        "status_filter": status,
        "page": page,
        "per_page": per_page,
        "total_pages": total_pages,
    })
    return templates.TemplateResponse(request=request, name="admin/pages.html", context=ctx)


@router.post("/pages/create")
async def admin_pages_create(
    request: Request,
    title: str = Form(...),
    slug: str = Form(""),
    status: str = Form("draft"),
    content: str = Form(""),
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)
    _require_csrf(request, csrf_token)

    clean_title = title.strip()
    if not clean_title:
        return _redirect("/admin/pages", error="Page title is required.")
    final_slug = _slugify(clean_title, slug)
    pstatus = status if status in ALLOWED_POST_STATUSES else "draft"
    db.add(AdminPost(
        title=clean_title[:255],
        slug=final_slug[:255],
        post_type="page",
        status=pstatus,
        content=content.strip(),
        author=admin.username,
    ))
    db.commit()
    _log_audit(db, admin.username, "page.create", request, target=final_slug, details=f"Status: {pstatus}")
    return _redirect("/admin/pages", notice=f"Page '{clean_title}' created.")


@router.get("/pages/core/edit", response_class=HTMLResponse)
async def admin_edit_core_page(request: Request, slug: str, db: Session = Depends(get_db)):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)
    if slug not in PAGES_DATA:
        return _redirect("/admin/pages", error="Core page route not found.")

    base = PAGES_DATA[slug]
    ov = db.query(PageOverride).filter(PageOverride.slug == slug).first()
    # Homepage hero intentionally omits the previously removed display headline.
    default_headline = "" if slug == "/" else base.get("headline", "")
    ctx = _common_ctx(request, db, admin, "pages")
    ctx.update({
        "slug": slug,
        "has_override": bool(ov),
        "meta_title": (ov.meta_title if ov and ov.meta_title else base.get("title", "")),
        "meta_description": (ov.meta_description if ov and ov.meta_description else base.get("description", "")),
        "headline": (ov.headline if ov and ov.headline else default_headline),
        "subhead": (ov.subhead if ov and ov.subhead else base.get("subhead", "")),
        "overview": (ov.overview if ov and ov.overview else base.get("overview", "")),
        "default_headline": default_headline,
        "is_homepage": slug == "/",
    })
    return templates.TemplateResponse(request=request, name="admin/page_core_edit.html", context=ctx)


@router.post("/pages/core/edit")
async def admin_save_core_page(
    request: Request,
    slug: str = Form(...),
    meta_title: str = Form(""),
    meta_description: str = Form(""),
    headline: str = Form(""),
    subhead: str = Form(""),
    overview: str = Form(""),
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)
    _require_csrf(request, csrf_token)
    if slug not in PAGES_DATA:
        return _redirect("/admin/pages", error="Core page route not found.")

    ov = db.query(PageOverride).filter(PageOverride.slug == slug).first()
    if not ov:
        ov = PageOverride(slug=slug)
        db.add(ov)
    ov.meta_title = meta_title.strip()[:255]
    ov.meta_description = meta_description.strip()[:400]
    ov.headline = headline.strip()[:255]
    ov.subhead = subhead.strip()
    ov.overview = overview.strip()
    ov.updated_by = admin.username
    db.commit()
    _log_audit(db, admin.username, "page.override.save", request, target=slug)
    return _redirect("/admin/pages", notice=f"Saved live content override for {slug}.")


@router.post("/pages/core/reset")
async def admin_reset_core_page(
    request: Request,
    slug: str = Form(...),
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)
    _require_csrf(request, csrf_token)
    ov = db.query(PageOverride).filter(PageOverride.slug == slug).first()
    if ov:
        db.delete(ov)
        db.commit()
        _log_audit(db, admin.username, "page.override.reset", request, target=slug)
    return _redirect("/admin/pages", notice=f"Reset {slug} to default content.")


# ---------------- MEDIA LIBRARY (Grid/List, Type/Date Filters, Search, Bulk Delete) ----------------
@router.get("/media", response_class=HTMLResponse)
async def admin_media(
    request: Request,
    view: str = "grid",
    kind: str = "all",
    month: str = "all",
    q: str = "",
    db: Session = Depends(get_db),
):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)

    images, videos = _list_media_files()
    all_media = images + videos
    months = sorted({m["month"] for m in all_media if m.get("month")}, reverse=True)
    q_low = q.strip().lower()

    def _keep(item: dict) -> bool:
        if kind in {"image", "video"} and item["kind"] != kind:
            return False
        if month != "all" and item.get("month") != month:
            return False
        if q_low and q_low not in item["name"].lower():
            return False
        return True

    filtered_images = [f for f in images if _keep(f)]
    filtered_videos = [v for v in videos if _keep(v)]
    filtered_all = filtered_videos + filtered_images
    if view not in {"grid", "list"}:
        view = "grid"

    ctx = _common_ctx(request, db, admin, "media")
    ctx.update({
        "files": filtered_images,
        "videos": filtered_videos,
        "all_media": filtered_all,
        "view_mode": view,
        "kind_filter": kind if kind in {"all", "image", "video"} else "all",
        "month_filter": month,
        "months": months,
        "q": q.strip(),
        "max_upload_mb": MAX_UPLOAD_BYTES // (1024 * 1024),
    })
    return templates.TemplateResponse(request=request, name="admin/media.html", context=ctx)


@router.post("/media/bulk-delete")
async def admin_media_bulk_delete(
    request: Request,
    selected: list[str] = Form(default=[]),
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)
    _require_csrf(request, csrf_token)
    if not _is_administrator(admin):
        return _redirect("/admin/media", error="Only Administrators can delete media files.")
    if not selected:
        return _redirect("/admin/media", error="Select at least one media item.")

    deleted = 0
    for token in selected:
        if ":" not in token:
            continue
        kind, fname = token.split(":", 1)
        base_name = os.path.basename(fname)
        if not base_name or base_name != fname:
            continue
        target_dir = VIDEO_DIR if kind == "video" else IMAGE_DIR
        target_path = os.path.abspath(os.path.join(target_dir, base_name))
        if target_path.startswith(os.path.abspath(target_dir) + os.sep) and os.path.isfile(target_path):
            os.remove(target_path)
            deleted += 1
    _log_audit(db, admin.username, "media.bulk_delete", request, target=f"{deleted} files")
    return _redirect("/admin/media", notice=f"Deleted {deleted} media item(s).")


@router.post("/media/upload")
async def admin_media_upload(
    request: Request,
    file: UploadFile = File(...),
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)
    _require_csrf(request, csrf_token)

    original_name = os.path.basename(file.filename or "upload")
    ext = os.path.splitext(original_name)[1].lower()
    if ext not in ALLOWED_UPLOAD_EXTS:
        return _redirect("/admin/media", error=f"Unsupported file type: {ext or 'none'}.")

    safe_stem = re.sub(r"[^a-zA-Z0-9._-]", "_", os.path.splitext(original_name)[0]).strip("._-") or "media"
    safe_name = f"{safe_stem[:80]}{ext}"

    data = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) == 0:
        return _redirect("/admin/media", error="Uploaded file is empty.")
    if len(data) > MAX_UPLOAD_BYTES:
        return _redirect("/admin/media", error=f"File exceeds {MAX_UPLOAD_BYTES // (1024 * 1024)} MB limit.")

    target_dir = VIDEO_DIR if ext in ALLOWED_VIDEO_EXTS else IMAGE_DIR
    os.makedirs(target_dir, exist_ok=True)
    dest = os.path.abspath(os.path.join(target_dir, safe_name))
    if not dest.startswith(os.path.abspath(target_dir) + os.sep):
        return _redirect("/admin/media", error="Invalid destination path.")

    with open(dest, "wb") as f:
        f.write(data)
    _log_audit(db, admin.username, "media.upload", request, target=safe_name, details=f"Size: {len(data)} bytes")
    return _redirect("/admin/media", notice=f"Uploaded {safe_name}")


@router.post("/media/delete")
async def admin_media_delete(
    request: Request,
    kind: str = Form(...),
    filename: str = Form(...),
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)
    _require_csrf(request, csrf_token)
    if not _is_administrator(admin):
        return _redirect("/admin/media", error="Only Administrators can delete media files.")

    base_name = os.path.basename(filename)
    if not base_name or base_name != filename:
        return _redirect("/admin/media", error="Invalid filename.")

    target_dir = VIDEO_DIR if kind == "video" else IMAGE_DIR
    target_path = os.path.abspath(os.path.join(target_dir, base_name))
    if not target_path.startswith(os.path.abspath(target_dir) + os.sep) or not os.path.isfile(target_path):
        return _redirect("/admin/media", error="Media file not found.")

    os.remove(target_path)
    _log_audit(db, admin.username, "media.delete", request, target=base_name, details=f"Kind: {kind}")
    return _redirect("/admin/media", notice=f"Deleted {base_name}")


# ---------------- CONTACTS ----------------
@router.get("/contacts", response_class=HTMLResponse)
async def admin_contacts(request: Request, db: Session = Depends(get_db)):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)

    inquiries = db.query(ContactInquiry).order_by(ContactInquiry.created_at.desc()).all()
    advisories = db.query(AdvisoryRequest).order_by(AdvisoryRequest.created_at.desc()).all()
    dispatch_logs = (
        db.query(EmailDispatchLog)
        .filter(EmailDispatchLog.kind == "inquiry")
        .order_by(EmailDispatchLog.created_at.desc())
        .limit(60)
        .all()
    )
    recipients = db.query(EmailRecipient).order_by(EmailRecipient.id.asc()).all()
    ctx = _common_ctx(request, db, admin, "contacts")
    ctx.update({
        "inquiries": inquiries,
        "advisories": advisories,
        "dispatch_logs": dispatch_logs,
        "email_recipients": recipients,
    })
    return templates.TemplateResponse(request=request, name="admin/contacts.html", context=ctx)


# ---------------- USERS, SECURITY & PASSWORD CHANGE ----------------
@router.get("/api/generate-password")
async def admin_generate_password(request: Request, length: int = 20, db: Session = Depends(get_db)):
    admin = get_current_admin(request, db)
    if not admin:
        return JSONResponse({"error": "Authentication required"}, status_code=401)
    pw = generate_secure_password(length)
    return JSONResponse(
        {"password": pw, "length": len(pw)},
        headers={"Cache-Control": "no-store"},
    )


# ---------------- APPEARANCE ----------------
@router.get("/appearance", response_class=HTMLResponse)
async def admin_appearance(request: Request, db: Session = Depends(get_db)):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)
    if not _is_administrator(admin):
        return _redirect("/admin", error="Only Administrators can manage Appearance.")

    ctx = _common_ctx(request, db, admin, "appearance")
    return templates.TemplateResponse(request=request, name="admin/appearance.html", context=ctx)


@router.post("/contacts/form-settings")
async def admin_contacts_form_settings(
    request: Request,
    contact_form_heading: str = Form(...),
    contact_form_button: str = Form(...),
    contact_service_options: str = Form(...),
    contact_sla_note: str = Form(""),
    public_contact_email: str = Form(""),
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)
    _require_csrf(request, csrf_token)
    if not _is_administrator(admin):
        return _redirect("/admin/contacts", error="Only Administrators can edit contact form definitions.")

    heading = contact_form_heading.strip()
    button_lbl = contact_form_button.strip()
    if not heading or not button_lbl:
        return _redirect("/admin/contacts", error="Form heading and button label are required.")

    clean_hr_email = public_contact_email.strip()
    if clean_hr_email and not EMAIL_RE.fullmatch(clean_hr_email):
        return _redirect("/admin/contacts", error="Enter a valid HR / Contact Email address.")

    seen = set()
    opts = []
    for line in contact_service_options.splitlines():
        item = line.strip()[:100]
        if item and item not in seen:
            seen.add(item)
            opts.append(item)
    if not opts:
        return _redirect("/admin/contacts", error="Provide at least one service option.")
    if len(opts) > 25:
        return _redirect("/admin/contacts", error="Maximum of 25 service options allowed.")

    _set_setting(db, "contact_form_heading", heading[:120])
    _set_setting(db, "contact_form_button", button_lbl[:60])
    _set_setting(db, "contact_service_options", "\n".join(opts)[:1000])
    _set_setting(db, "contact_sla_note", contact_sla_note.strip()[:300])
    if clean_hr_email:
        _set_setting(db, "public_contact_email", clean_hr_email[:255])
    _log_audit(db, admin.username, "contact_form.update", request, target="contact_form_definition")
    return _redirect("/admin/contacts", notice="Contact form definition updated.")


@router.post("/contacts/form-settings/reset")
async def admin_contacts_form_settings_reset(
    request: Request,
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)
    _require_csrf(request, csrf_token)
    if not _is_administrator(admin):
        return _redirect("/admin/contacts", error="Only Administrators can reset contact form definitions.")

    for key in ["contact_form_heading", "contact_form_button", "contact_service_options", "contact_sla_note", "public_contact_email"]:
        row = db.query(SiteSetting).filter(SiteSetting.key == key).first()
        if row:
            db.delete(row)
    db.commit()
    _log_audit(db, admin.username, "contact_form.reset", request, target="contact_form_definition")
    return _redirect("/admin/contacts", notice="Contact form definition reset to defaults.")


@router.post("/appearance")
async def admin_appearance_save(
    request: Request,
    default_theme: str = Form("light"),
    header_cta_label: str = Form("Contact us"),
    footer_description: str = Form(""),
    sap_partner_note: str = Form(""),
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)
    _require_csrf(request, csrf_token)
    if not _is_administrator(admin):
        return _redirect("/admin", error="Only Administrators can update Appearance.")
    if default_theme not in ALLOWED_THEMES:
        return _redirect("/admin/appearance", error="Invalid theme choice.")

    _set_setting(db, "default_theme", default_theme)
    _set_setting(db, "header_cta_label", header_cta_label.strip()[:40] or "Contact us")
    _set_setting(db, "footer_description", footer_description.strip()[:500])
    _set_setting(db, "sap_partner_note", sap_partner_note.strip()[:500])
    _log_audit(db, admin.username, "appearance.update", request, target="appearance", details=default_theme)
    return _redirect("/admin/appearance", notice="Appearance settings saved.")


# ---------------- USERS, SEARCH, ROLE FILTERS, BULK ACTIONS & OTP PASSWORD CHANGE ----------------
@router.get("/users", response_class=HTMLResponse)
async def admin_users(
    request: Request,
    q: str = "",
    role_filter: str = "all",
    db: Session = Depends(get_db),
):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)

    s_map = get_settings_map(db)
    admin_email_fallback = s_map.get("admin_email", "HR@sumerutechnologies.com")

    # Project only safe non-secret fields; never expose password hashes.
    raw_users = db.query(
        AdminUser.id,
        AdminUser.username,
        AdminUser.display_name,
        AdminUser.role,
        AdminUser.is_active,
        AdminUser.last_login_at,
        AdminUser.last_login_ip,
        AdminUser.created_at,
    ).order_by(AdminUser.id.asc()).all()

    profiles = {p.user_id: p.email for p in db.query(AdminUserProfile).all()}
    all_users = [
        {
            "id": u.id,
            "username": u.username,
            "display_name": u.display_name,
            "role": u.role,
            "is_active": u.is_active,
            "last_login_at": u.last_login_at,
            "last_login_ip": u.last_login_ip,
            "created_at": u.created_at,
            "email": profiles.get(u.id) or admin_email_fallback,
        }
        for u in raw_users
    ]

    if not _is_administrator(admin):
        visible_users = [u for u in all_users if u["id"] == admin.id]
    else:
        visible_users = all_users

    role_counts = {
        "all": len(visible_users),
        "Administrator": sum(1 for u in visible_users if u["role"] == "Administrator"),
        "Editor": sum(1 for u in visible_users if u["role"] == "Editor"),
    }

    query_text = q.strip().lower()
    filtered_users = visible_users
    if role_filter in ALLOWED_ROLES:
        filtered_users = [u for u in filtered_users if u["role"] == role_filter]
    else:
        role_filter = "all"
    if query_text:
        filtered_users = [
            u for u in filtered_users
            if query_text in u["username"].lower()
            or query_text in u["display_name"].lower()
            or query_text in (u["email"] or "").lower()
        ]

    logs = db.query(AdminLoginLog).order_by(AdminLoginLog.created_at.desc()).limit(30).all()
    audits = db.query(AdminAuditLog).order_by(AdminAuditLog.created_at.desc()).limit(30).all()

    # Analytics for SVG Pie Charts & Per-Admin Activity Summary
    login_ok = db.query(AdminLoginLog).filter(AdminLoginLog.success == True).count()
    login_fail = db.query(AdminLoginLog).filter(AdminLoginLog.success == False).count()
    login_total = login_ok + login_fail
    login_stats = {
        "success": login_ok,
        "failed": login_fail,
        "total": login_total,
        "success_pct": round((login_ok / login_total) * 100, 1) if login_total else 0,
        "failed_pct": round((login_fail / login_total) * 100, 1) if login_total else 0,
    }

    email_ok = db.query(EmailDispatchLog).filter(EmailDispatchLog.success == True).count()
    email_fail = db.query(EmailDispatchLog).filter(EmailDispatchLog.success == False).count()
    email_total = email_ok + email_fail
    email_stats = {
        "sent": email_ok,
        "failed": email_fail,
        "total": email_total,
        "sent_pct": round((email_ok / email_total) * 100, 1) if email_total else 0,
        "failed_pct": round((email_fail / email_total) * 100, 1) if email_total else 0,
    }

    all_login_rows = db.query(AdminLoginLog).all()
    all_audit_rows = db.query(AdminAuditLog).all()
    per_admin_stats = []
    for u in visible_users:
        uname = u["username"]
        ok_cnt = sum(1 for r in all_login_rows if r.username_attempted == uname and r.success)
        fail_cnt = sum(1 for r in all_login_rows if r.username_attempted == uname and not r.success)
        act_cnt = sum(1 for r in all_audit_rows if r.actor == uname)
        maint_cnt = sum(1 for r in all_audit_rows if r.actor == uname and r.action == "maintenance.toggle")
        per_admin_stats.append({
            "username": uname,
            "role": u["role"],
            "logins_ok": ok_cnt,
            "logins_fail": fail_cnt,
            "actions": act_cnt,
            "maintenance_toggles": maint_cnt,
        })

    dispatch_logs = db.query(EmailDispatchLog).order_by(EmailDispatchLog.created_at.desc()).limit(40).all()

    ctx = _common_ctx(request, db, admin, "users")
    ctx.update({
        "users": filtered_users,
        "all_target_users": visible_users,
        "role_counts": role_counts,
        "role_filter": role_filter,
        "q": q.strip(),
        "smtp_status": get_smtp_status(),
        "require_password_otp": s_map.get("require_password_otp", "true") == "true",
        "default_user_role": s_map.get("default_user_role", "Editor"),
        "logs": logs if _is_administrator(admin) else [],
        "audits": audits if _is_administrator(admin) else [],
        "login_stats": login_stats,
        "email_stats": email_stats,
        "per_admin_stats": per_admin_stats,
        "dispatch_logs": dispatch_logs if _is_administrator(admin) else [],
    })
    return templates.TemplateResponse(request=request, name="admin/users.html", context=ctx)


@router.post("/users/bulk")
async def admin_users_bulk(
    request: Request,
    bulk_action: str = Form(...),
    user_ids: list[int] = Form(default=[]),
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)
    _require_csrf(request, csrf_token)
    if not _is_administrator(admin):
        return _redirect("/admin/users", error="Only Administrators can perform bulk user actions.")
    if not user_ids:
        return _redirect("/admin/users", error="Select at least one user.")

    allowed_actions = {"activate", "deactivate", "role_editor", "role_admin"}
    if bulk_action not in allowed_actions:
        return _redirect("/admin/users", error="Invalid bulk action.")

    changed = 0
    skipped_self = False
    for uid in user_ids:
        user = db.query(AdminUser).filter(AdminUser.id == uid).first()
        if not user:
            continue
        if user.id == admin.id and bulk_action in {"deactivate", "role_editor"}:
            skipped_self = True
            continue
        if bulk_action == "activate":
            user.is_active = True
        elif bulk_action == "deactivate":
            user.is_active = False
        elif bulk_action == "role_editor":
            user.role = "Editor"
        elif bulk_action == "role_admin":
            user.role = "Administrator"
        changed += 1
    db.commit()
    _log_audit(db, admin.username, f"user.bulk.{bulk_action}", request, target=f"{changed} users")
    note = f"Updated {changed} user(s)."
    if skipped_self:
        note += " Skipped self-lockout/demotion."
    return _redirect("/admin/users", notice=note)


@router.post("/users/create")
async def admin_users_create(
    request: Request,
    username: str = Form(...),
    display_name: str = Form(...),
    email: str = Form(""),
    role: str = Form("Editor"),
    password: str = Form(...),
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)
    _require_csrf(request, csrf_token)
    if not _is_administrator(admin):
        return _redirect("/admin/users", error="Only Administrators can create user accounts.")

    uname = username.strip()
    if not re.fullmatch(r"[a-zA-Z0-9._-]{3,64}", uname):
        return _redirect("/admin/users", error="Username must be 3-64 chars (letters, digits, ., _, -).")
    clean_email = email.strip()
    if clean_email and not EMAIL_RE.fullmatch(clean_email):
        return _redirect("/admin/users", error="Enter a valid email address.")
    if role not in ALLOWED_ROLES:
        return _redirect("/admin/users", error="Invalid role selected.")
    ok, msg = validate_password_strength(password)
    if not ok:
        return _redirect("/admin/users", error=msg)
    if db.query(AdminUser).filter(AdminUser.username == uname).first():
        return _redirect("/admin/users", error=f"Username '{uname}' already exists.")

    new_user = AdminUser(
        username=uname,
        display_name=(display_name.strip() or uname)[:120],
        role=role,
        password_hash=hash_password(password),
        is_active=True,
    )
    db.add(new_user)
    db.flush()
    if clean_email:
        db.add(AdminUserProfile(user_id=new_user.id, email=clean_email[:255]))
    db.commit()
    _log_audit(db, admin.username, "user.create", request, target=uname, details=f"Role: {role}")
    return _redirect("/admin/users", notice=f"User '{uname}' created.")


@router.post("/users/request-otp")
async def admin_request_password_otp(
    request: Request,
    target_user_id: int = Form(...),
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)
    _require_csrf(request, csrf_token)

    target = db.query(AdminUser).filter(AdminUser.id == target_user_id).first()
    if not target:
        return _redirect("/admin/users", error="Target user not found.")
    if target.id != admin.id and not _is_administrator(admin):
        return _redirect("/admin/users", error="Not authorized to request an OTP for another user.")

    s_map = get_settings_map(db)
    dest_email = _get_user_email(db, target.id, s_map.get("admin_email", ""))
    if not dest_email or not EMAIL_RE.fullmatch(dest_email):
        return _redirect("/admin/users", error="Set a valid Administration Email in General Settings before requesting an OTP.")

    # Fail closed immediately when SMTP is not configured
    if not get_smtp_status()["configured"]:
        _log_audit(db, admin.username, "otp.request.unconfigured", request, target=target.username, details="SMTP not configured")
        return _redirect(
            "/admin/users",
            error="Email delivery is not configured. Set SUMERU_SMTP_HOST, SUMERU_SMTP_PORT, and SUMERU_SMTP_FROM before requesting an OTP.",
        )

    # Rate limit: 60s cooldown and max 5 OTP requests per hour per target account
    now = utc_now()
    recent_rows = (
        db.query(AdminPasswordOTP)
        .filter(
            AdminPasswordOTP.target_user_id == target.id,
            AdminPasswordOTP.created_at >= now - datetime.timedelta(hours=1),
        )
        .order_by(AdminPasswordOTP.created_at.desc())
        .all()
    )
    if recent_rows:
        last_ts = recent_rows[0].created_at
        if last_ts.tzinfo is None:
            last_ts = last_ts.replace(tzinfo=datetime.timezone.utc)
        elapsed = (now - last_ts).total_seconds()
        if elapsed < OTP_REQUEST_COOLDOWN_SECONDS:
            wait_s = int(OTP_REQUEST_COOLDOWN_SECONDS - elapsed) + 1
            _log_audit(db, admin.username, "otp.request.rate_limited", request, target=target.username, details="Cooldown active")
            return _redirect("/admin/users", error=f"Please wait {wait_s}s before requesting another OTP.")
        if len(recent_rows) >= OTP_MAX_REQUESTS_PER_HOUR:
            _log_audit(db, admin.username, "otp.request.rate_limited", request, target=target.username, details="Hourly cap reached")
            return _redirect("/admin/users", error="Too many OTP requests in the past hour. Try again later.")

    code = f"{secrets.randbelow(1_000_000):06d}"
    sent, message = send_otp_email(dest_email, code, target.username, s_map.get("site_title", "Sumeru Technologies LLC"))
    provider = str(get_smtp_status().get("active_provider", "none"))
    db.add(EmailDispatchLog(
        kind="otp",
        reference_id=f"OTP-{target.username}",
        recipient=dest_email[:255],
        subject=f"Admin Password Change OTP ({target.username})",
        provider=provider[:32],
        success=sent,
        error_detail=(None if sent else (message or "")[:300]),
    ))
    db.commit()
    if not sent:
        _log_audit(db, admin.username, "otp.request.failed", request, target=target.username, details="Email delivery failed")
        return _redirect("/admin/users", error=message)

    # Invalidate older unused OTPs for this target
    db.query(AdminPasswordOTP).filter(
        AdminPasswordOTP.target_user_id == target.id,
        AdminPasswordOTP.used == False,
    ).update({"used": True})
    db.add(AdminPasswordOTP(
        requested_by_id=admin.id,
        target_user_id=target.id,
        destination_email=dest_email[:255],
        code_hash=_hash_otp(code),
        attempts=0,
        used=False,
        expires_at=utc_now() + datetime.timedelta(minutes=OTP_TTL_MINUTES),
    ))
    db.commit()
    _log_audit(db, admin.username, "otp.request.sent", request, target=target.username, details=f"Sent to {dest_email}")
    return _redirect("/admin/users", notice=f"6-digit verification code sent to {dest_email} (expires in {OTP_TTL_MINUTES} minutes).")


@router.post("/users/change-password")
async def admin_change_password(
    request: Request,
    target_user_id: int = Form(...),
    current_password: str = Form(""),
    otp_code: str = Form(""),
    new_password: str = Form(...),
    confirm_password: str = Form(...),
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)
    _require_csrf(request, csrf_token)

    if new_password != confirm_password:
        return _redirect("/admin/users", error="New password and confirmation do not match.")
    ok, msg = validate_password_strength(new_password)
    if not ok:
        return _redirect("/admin/users", error=msg)

    target = db.query(AdminUser).filter(AdminUser.id == target_user_id).first()
    if not target:
        return _redirect("/admin/users", error="Target user not found.")

    if target.id == admin.id:
        if not verify_password(current_password, admin.password_hash):
            _log_audit(db, admin.username, "password.change.denied", request, target=target.username, details="Incorrect current password")
            return _redirect("/admin/users", error="Current password is incorrect.")
    elif not _is_administrator(admin):
        return _redirect("/admin/users", error="You are not authorized to change another user's password.")

    s_map = get_settings_map(db)
    require_otp = s_map.get("require_password_otp", "true") == "true"
    if require_otp:
        submitted = otp_code.strip()
        if not submitted:
            return _redirect("/admin/users", error="Email OTP verification code is required. Request a code first (requires SMTP configuration).")
        otp_row = (
            db.query(AdminPasswordOTP)
            .filter(
                AdminPasswordOTP.target_user_id == target.id,
                AdminPasswordOTP.requested_by_id == admin.id,
                AdminPasswordOTP.used == False,
            )
            .order_by(AdminPasswordOTP.created_at.desc())
            .first()
        )
        if not otp_row:
            return _redirect("/admin/users", error="No active OTP found. Request a new verification code.")
        exp = otp_row.expires_at
        if exp.tzinfo is None:
            exp = exp.replace(tzinfo=datetime.timezone.utc)
        if utc_now() > exp:
            otp_row.used = True
            db.commit()
            return _redirect("/admin/users", error="OTP has expired. Request a new verification code.")
        if otp_row.attempts >= OTP_MAX_ATTEMPTS:
            otp_row.used = True
            db.commit()
            return _redirect("/admin/users", error="Too many invalid OTP attempts. Request a new verification code.")
        if not hmac.compare_digest(_hash_otp(submitted), otp_row.code_hash):
            otp_row.attempts += 1
            if otp_row.attempts >= OTP_MAX_ATTEMPTS:
                otp_row.used = True
            db.commit()
            _log_audit(db, admin.username, "password.change.otp_failed", request, target=target.username, details=f"Attempt {otp_row.attempts}")
            return _redirect("/admin/users", error="Invalid OTP verification code.")
        otp_row.used = True

    target.password_hash = hash_password(new_password)
    db.commit()
    _log_audit(db, admin.username, "password.change", request, target=target.username, details="Password updated securely")
    return _redirect("/admin/users", notice=f"Password updated for '{target.username}'.")


# ---------------- GENERAL SETTINGS ----------------
@router.get("/settings", response_class=HTMLResponse)
async def admin_settings_page(request: Request, db: Session = Depends(get_db)):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)
    if not _is_administrator(admin):
        return _redirect("/admin", error="Only Administrators can access General Settings.")

    s_map = get_settings_map(db)
    images, _ = _list_media_files()
    now_utc = datetime.datetime.now(datetime.timezone.utc)

    date_previews = [
        (fmt, format_dt(now_utc, {**s_map, "date_format": fmt}, include_time=False))
        for fmt in DATE_FORMAT_MAP.keys()
    ]
    time_previews = [
        (fmt, now_utc.astimezone(_safe_tz(s_map.get("site_timezone", "UTC"))).strftime(py_fmt))
        for fmt, py_fmt in TIME_FORMAT_MAP.items()
    ]

    recipients = db.query(EmailRecipient).order_by(EmailRecipient.id.asc()).all()
    dispatch_logs = db.query(EmailDispatchLog).order_by(EmailDispatchLog.created_at.desc()).limit(25).all()
    ctx = _common_ctx(request, db, admin, "settings")
    ctx.update({
        "languages": LANGUAGE_CHOICES,
        "timezones": TIMEZONE_CHOICES,
        "date_previews": date_previews,
        "time_previews": time_previews,
        "media_images": images,
        "smtp_status": get_smtp_status(),
        "email_recipients": recipients,
        "dispatch_logs": dispatch_logs,
        "current_preview": format_dt(now_utc, s_map, include_time=True),
    })
    return templates.TemplateResponse(request=request, name="admin/settings.html", context=ctx)


def _safe_tz(tz_name: str):
    from zoneinfo import ZoneInfo
    try:
        return ZoneInfo(tz_name)
    except Exception:
        return datetime.timezone.utc


@router.post("/settings")
async def admin_settings_save(
    request: Request,
    site_title: str = Form(...),
    site_tagline: str = Form(""),
    site_logo: str = Form(""),
    site_icon: str = Form(""),
    site_url: str = Form("https://sumerutechnologies.com"),
    home_url: str = Form("https://sumerutechnologies.com"),
    admin_email: str = Form("HR@sumerutechnologies.com"),
    public_contact_email: str = Form(""),
    membership_open: str = Form("false"),
    default_user_role: str = Form("Editor"),
    require_password_otp: str = Form("true"),
    site_language: str = Form("en-US"),
    site_timezone: str = Form("America/Chicago"),
    date_format: str = Form("YYYY-MM-DD"),
    time_format: str = Form("h:mm A"),
    sap_partner_note: str = Form(""),
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)
    _require_csrf(request, csrf_token)
    if not _is_administrator(admin):
        return _redirect("/admin", error="Only Administrators can update General Settings.")

    clean_title = site_title.strip()
    if not clean_title:
        return _redirect("/admin/settings", error="Site title is required.")
    if not is_safe_url(site_logo.strip()) or not is_safe_url(site_icon.strip()):
        return _redirect("/admin/settings", error="Logo and icon must be a root-relative path or http(s) URL.")
    if not is_safe_url(site_url.strip()) or not is_safe_url(home_url.strip()):
        return _redirect("/admin/settings", error="Site URL and Home URL must be http(s) URLs or root-relative paths.")
    clean_admin_email = admin_email.strip()
    if not EMAIL_RE.fullmatch(clean_admin_email):
        return _redirect("/admin/settings", error="Enter a valid Administration Email address.")
    clean_hr_email = public_contact_email.strip() or clean_admin_email
    if not EMAIL_RE.fullmatch(clean_hr_email):
        return _redirect("/admin/settings", error="Enter a valid HR / Contact Email address.")
    if default_user_role not in ALLOWED_ROLES:
        return _redirect("/admin/settings", error="Invalid default user role.")
    if site_language not in ALLOWED_LANG_CODES:
        return _redirect("/admin/settings", error="Invalid language selected.")
    if site_timezone not in ALLOWED_TIMEZONES:
        return _redirect("/admin/settings", error="Invalid timezone selected.")
    if date_format not in DATE_FORMAT_MAP:
        return _redirect("/admin/settings", error="Invalid date format selected.")
    if time_format not in TIME_FORMAT_MAP:
        return _redirect("/admin/settings", error="Invalid time format selected.")

    updates = {
        "site_title": clean_title[:160],
        "site_tagline": site_tagline.strip()[:250],
        "site_logo": site_logo.strip()[:300] or "/static/images/sumeru/SUMERU_New-mobile.png",
        "site_icon": site_icon.strip()[:300] or "/static/images/sumeru/SUMERU_New-mobile.png",
        "site_url": site_url.strip()[:250],
        "home_url": home_url.strip()[:250],
        "admin_email": clean_admin_email[:255],
        "public_contact_email": clean_hr_email[:255],
        "membership_open": "true" if membership_open == "true" else "false",
        "default_user_role": default_user_role,
        "require_password_otp": "true" if require_password_otp == "true" else "false",
        "site_language": site_language,
        "site_timezone": site_timezone,
        "date_format": date_format,
        "time_format": time_format,
        "sap_partner_note": sap_partner_note.strip()[:500],
    }
    for k, v in updates.items():
        _set_setting(db, k, v)

    _log_audit(db, admin.username, "settings.update", request, target="general_settings", details=f"tz={site_timezone}, lang={site_language}, otp={updates['require_password_otp']}")
    return _redirect("/admin/settings", notice="General settings saved.")


@router.post("/settings/recipients/add")
async def admin_add_email_recipient(
    request: Request,
    email: str = Form(...),
    label: str = Form("Representative"),
    purpose: str = Form("inquiries"),
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)
    _require_csrf(request, csrf_token)
    if not _is_administrator(admin):
        return _redirect("/admin/settings", error="Only Administrators can manage email recipients.")

    clean_email = email.strip()
    if not EMAIL_RE.fullmatch(clean_email):
        return _redirect("/admin/settings", error="Enter a valid email address.")
    if purpose not in {"inquiries", "otp", "both"}:
        purpose = "inquiries"
    if db.query(EmailRecipient).filter(EmailRecipient.email == clean_email).first():
        return _redirect("/admin/settings", error=f"'{clean_email}' is already in the recipient list.")

    db.add(EmailRecipient(
        email=clean_email[:255],
        label=(label.strip() or "Representative")[:120],
        purpose=purpose,
        is_active=True,
        added_by=admin.username,
    ))
    db.commit()
    _log_audit(db, admin.username, "recipient.add", request, target=clean_email, details=f"purpose={purpose}")
    return _redirect("/admin/settings", notice=f"Added recipient '{clean_email}'.")


@router.post("/settings/recipients/{rid}/toggle")
async def admin_toggle_email_recipient(
    rid: int,
    request: Request,
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)
    _require_csrf(request, csrf_token)
    if not _is_administrator(admin):
        return _redirect("/admin/settings", error="Only Administrators can manage email recipients.")
    rec = db.query(EmailRecipient).filter(EmailRecipient.id == rid).first()
    if rec:
        rec.is_active = not rec.is_active
        db.commit()
        _log_audit(db, admin.username, "recipient.toggle", request, target=rec.email, details=f"active={rec.is_active}")
    return _redirect("/admin/settings", notice="Recipient status updated.")


@router.post("/settings/recipients/{rid}/delete")
async def admin_delete_email_recipient(
    rid: int,
    request: Request,
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)
    _require_csrf(request, csrf_token)
    if not _is_administrator(admin):
        return _redirect("/admin/settings", error="Only Administrators can manage email recipients.")
    rec = db.query(EmailRecipient).filter(EmailRecipient.id == rid).first()
    if rec:
        addr = rec.email
        db.delete(rec)
        db.commit()
        _log_audit(db, admin.username, "recipient.delete", request, target=addr)
    return _redirect("/admin/settings", notice="Recipient removed.")


@router.post("/settings/test-email")
async def admin_send_test_email(
    request: Request,
    test_to_email: str = Form(...),
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)
    _require_csrf(request, csrf_token)
    if not _is_administrator(admin):
        return _redirect("/admin/settings", error="Only Administrators can send test emails.")

    target_email = test_to_email.strip()
    if not EMAIL_RE.fullmatch(target_email):
        return _redirect("/admin/settings", error="Enter a valid recipient email for the test.")

    s_map = get_settings_map(db)
    site_title = s_map.get("site_title", "Sumeru Technologies LLC")
    subj = f"{site_title}: Email Delivery Test"
    active_prov = get_smtp_status().get("active_provider")
    ok, provider, detail = send_email_detailed(
        to_email=target_email,
        subject=subj,
        body=f"This is a test email from {site_title} Admin Console via provider '{active_prov}'."
    )
    db.add(EmailDispatchLog(
        kind="test",
        reference_id="TEST",
        recipient=target_email[:255],
        subject=subj[:255],
        provider=provider[:32],
        success=ok,
        error_detail=(None if ok else (detail or "")[:300]),
    ))
    db.commit()
    _log_audit(db, admin.username, "email.test", request, target=target_email, details=f"provider={provider}, ok={ok}")
    if ok:
        return _redirect("/admin/settings", notice=f"Test email delivered to {target_email} via {provider}.")
    return _redirect("/admin/settings", error=f"Test email failed: {detail}")


@router.get("/maintenance-preview", response_class=HTMLResponse)
async def admin_maintenance_preview(request: Request, db: Session = Depends(get_db)):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)
    s_map = get_settings_map(db)
    return templates.TemplateResponse(
        request=request,
        name="admin/maintenance.html",
        context={"message": s_map.get("maintenance_message", "Scheduled maintenance in progress.")},
    )


# ---------------- TOOLS & BACKUPS ----------------
@router.get("/tools", response_class=HTMLResponse)
async def admin_tools(request: Request, db: Session = Depends(get_db)):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)
    if not _is_administrator(admin):
        return _redirect("/admin", error="Only Administrators can access Tools & Backups.")

    ctx = _common_ctx(request, db, admin, "tools")
    return templates.TemplateResponse(request=request, name="admin/tools.html", context=ctx)


@router.post("/toggle-maintenance")
async def admin_toggle_maintenance(
    request: Request,
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)
    _require_csrf(request, csrf_token)
    if not _is_administrator(admin):
        return _redirect("/admin", error="Only Administrators can toggle maintenance mode.")

    s_map = get_settings_map(db)
    current = s_map.get("under_construction", "false") == "true"
    new_val = "false" if current else "true"
    _set_setting(db, "under_construction", new_val)
    _log_audit(db, admin.username, "maintenance.toggle", request, target="under_construction", details=f"Set to {new_val}")
    return _redirect(_safe_referer_path(request, "/admin/tools"), notice=f"Under Construction mode {'ENABLED' if new_val == 'true' else 'DISABLED'}.")


@router.post("/delete-cache")
async def admin_delete_cache(
    request: Request,
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)
    _require_csrf(request, csrf_token)

    new_ver = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d%H%M%S")
    _set_setting(db, "cache_version", new_ver)
    _log_audit(db, admin.username, "cache.purge", request, target="cache_version", details=f"v{new_ver}")
    return _redirect(_safe_referer_path(request, "/admin"), notice=f"Cache cleared (v{new_ver})")


@router.post("/maintenance-message")
async def admin_update_maintenance_msg(
    request: Request,
    maintenance_message: str = Form(...),
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)
    _require_csrf(request, csrf_token)
    if not _is_administrator(admin):
        return _redirect("/admin", error="Only Administrators can update maintenance settings.")

    _set_setting(db, "maintenance_message", maintenance_message.strip()[:500])
    _log_audit(db, admin.username, "maintenance.message", request, target="maintenance_message")
    return _redirect("/admin/tools", notice="Maintenance message saved.")


@router.get("/backup-db")
async def admin_backup_db(request: Request, db: Session = Depends(get_db)):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)
    if not _is_administrator(admin):
        return RedirectResponse(url="/admin?error=Only+Administrators+can+download+backups.", status_code=303)

    db_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "sumeru_enterprise.db"))
    if not os.path.exists(db_path):
        db_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "sumeru_enterprise.db"))
    _log_audit(db, admin.username, "db.backup", request, target="sumeru_enterprise.db")
    return FileResponse(
        db_path,
        filename=f"sumeru_backup_{datetime.date.today().isoformat()}.db",
        media_type="application/octet-stream",
    )
