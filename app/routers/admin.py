import datetime
import hashlib
import hmac
import os
import re
import secrets
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.database import get_db, hash_password, verify_password
from app.models.db_models import (
    AdminLoginLog,
    AdminPost,
    AdminUser,
    AdvisoryRequest,
    ContactInquiry,
    SiteSetting,
    utc_now,
)

router = APIRouter(prefix="/admin", tags=["Admin Console"])

templates_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "templates"))
templates = Jinja2Templates(directory=templates_dir)

SESSION_COOKIE = "sumeru_admin_session"
_SECRET_KEY = os.getenv("SUMERU_ADMIN_SECRET", "sumeru-enterprise-admin-hmac-key-2026")


def _sign_session(username: str) -> str:
    ts = str(int(datetime.datetime.now(datetime.timezone.utc).timestamp()))
    payload = f"{username}|{ts}"
    sig = hmac.new(_SECRET_KEY.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{payload}|{sig}"


def verify_session_cookie(cookie_val: Optional[str]) -> Optional[str]:
    if not cookie_val:
        return None
    parts = cookie_val.split("|")
    if len(parts) != 3:
        return None
    username, ts, sig = parts
    payload = f"{username}|{ts}"
    expected = hmac.new(_SECRET_KEY.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(sig, expected):
        return None
    return username


def get_current_admin(request: Request, db: Session) -> Optional[AdminUser]:
    username = verify_session_cookie(request.cookies.get(SESSION_COOKIE))
    if not username:
        return None
    return db.query(AdminUser).filter(AdminUser.username == username, AdminUser.is_active == True).first()


def get_settings_map(db: Session) -> dict[str, str]:
    rows = db.query(SiteSetting).all()
    return {r.key: r.value for r in rows}


def _set_setting(db: Session, key: str, value: str):
    row = db.query(SiteSetting).filter(SiteSetting.key == key).first()
    if row:
        row.value = value
    else:
        db.add(SiteSetting(key=key, value=value))
    db.commit()


def _common_ctx(request: Request, db: Session, admin: AdminUser, active_tab: str):
    s_map = get_settings_map(db)
    return {
        "request": request,
        "admin": admin,
        "active_tab": active_tab,
        "under_construction": s_map.get("under_construction", "false") == "true",
        "cache_version": s_map.get("cache_version", "20261207-5"),
        "site_title": s_map.get("site_title", "Sumeru Technologies LLC"),
        "maintenance_message": s_map.get("maintenance_message", ""),
    }


@router.get("/login", response_class=HTMLResponse)
async def admin_login_page(request: Request, db: Session = Depends(get_db)):
    if get_current_admin(request, db):
        return RedirectResponse(url="/admin", status_code=303)
    return templates.TemplateResponse(request=request, name="admin/login.html", context={"error": None})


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

    user = db.query(AdminUser).filter(AdminUser.username == uname, AdminUser.is_active == True).first()
    if not user or not verify_password(password, user.password_hash):
        db.add(AdminLoginLog(
            username_attempted=uname,
            success=False,
            ip_address=ip,
            user_agent=ua,
            note="Invalid username or password"
        ))
        db.commit()
        return templates.TemplateResponse(
            request=request,
            name="admin/login.html",
            context={"error": "Invalid admin ID or password. This attempt has been logged."},
            status_code=401,
        )

    user.last_login_at = utc_now()
    user.last_login_ip = ip
    db.add(AdminLoginLog(
        username_attempted=user.username,
        success=True,
        ip_address=ip,
        user_agent=ua,
        note=f"Authenticated as {user.role}"
    ))
    db.commit()

    resp = RedirectResponse(url="/admin", status_code=303)
    resp.set_cookie(
        key=SESSION_COOKIE,
        value=_sign_session(user.username),
        httponly=True,
        samesite="lax",
        max_age=60 * 60 * 12,
    )
    return resp


@router.get("/logout")
async def admin_logout():
    resp = RedirectResponse(url="/admin/login", status_code=303)
    resp.delete_cookie(SESSION_COOKIE)
    return resp


@router.get("", response_class=HTMLResponse)
@router.get("/", response_class=HTMLResponse)
async def admin_dashboard(request: Request, db: Session = Depends(get_db)):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)

    contacts_count = db.query(ContactInquiry).count()
    advisory_count = db.query(AdvisoryRequest).count()
    posts_count = db.query(AdminPost).count()
    recent_posts = db.query(AdminPost).order_by(AdminPost.updated_at.desc()).limit(6).all()
    recent_logins = db.query(AdminLoginLog).order_by(AdminLoginLog.created_at.desc()).limit(6).all()

    content_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "static", "images", "content"))
    media_count = len([f for f in os.listdir(content_dir) if os.path.isfile(os.path.join(content_dir, f))]) if os.path.exists(content_dir) else 0

    ctx = _common_ctx(request, db, admin, "dashboard")
    ctx.update({
        "contacts_count": contacts_count,
        "advisory_count": advisory_count,
        "posts_count": posts_count,
        "media_count": media_count,
        "recent_posts": recent_posts,
        "recent_logins": recent_logins,
        "notice": request.query_params.get("notice"),
    })
    return templates.TemplateResponse(request=request, name="admin/dashboard.html", context=ctx)


@router.post("/quick-draft")
async def admin_quick_draft(
    request: Request,
    title: str = Form(...),
    content: str = Form(""),
    post_type: str = Form("post"),
    db: Session = Depends(get_db),
):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)

    slug = "/" + re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    db.add(AdminPost(
        title=title.strip(),
        slug=slug,
        post_type=post_type,
        status="draft",
        content=content.strip(),
        author=admin.username,
    ))
    db.commit()
    return RedirectResponse(url="/admin?notice=Draft+saved", status_code=303)


@router.get("/posts", response_class=HTMLResponse)
async def admin_posts(request: Request, db: Session = Depends(get_db)):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)

    posts = db.query(AdminPost).order_by(AdminPost.updated_at.desc()).all()
    ctx = _common_ctx(request, db, admin, "posts")
    ctx.update({"posts": posts, "notice": request.query_params.get("notice")})
    return templates.TemplateResponse(request=request, name="admin/posts.html", context=ctx)


@router.post("/posts/{post_id}/toggle")
async def admin_toggle_post(post_id: int, request: Request, db: Session = Depends(get_db)):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)

    post = db.query(AdminPost).filter(AdminPost.id == post_id).first()
    if post:
        post.status = "published" if post.status == "draft" else "draft"
        db.commit()
    return RedirectResponse(url="/admin/posts?notice=Post+status+updated", status_code=303)


@router.post("/posts/{post_id}/delete")
async def admin_delete_post(post_id: int, request: Request, db: Session = Depends(get_db)):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)

    post = db.query(AdminPost).filter(AdminPost.id == post_id).first()
    if post:
        db.delete(post)
        db.commit()
    return RedirectResponse(url="/admin/posts?notice=Post+deleted", status_code=303)


@router.get("/pages", response_class=HTMLResponse)
async def admin_pages(request: Request, db: Session = Depends(get_db)):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)

    site_pages = [
        {"title": "Homepage (SAP Clean Core & 3D Globe)", "url": "/", "status": "Published"},
        {"title": "About Sumeru (Est. 1994)", "url": "/about", "status": "Published"},
        {"title": "Services Overview", "url": "/services", "status": "Published"},
        {"title": "SAP Practice & Clean Core", "url": "/solutions/sap", "status": "Published"},
        {"title": "Industries We Serve", "url": "/industries", "status": "Published"},
        {"title": "Enterprise Resources & Insights", "url": "/resources", "status": "Published"},
        {"title": "Careers @ Sumeru", "url": "/careers", "status": "Published"},
        {"title": "Contact & Global Offices", "url": "/contact", "status": "Published"},
    ]
    ctx = _common_ctx(request, db, admin, "pages")
    ctx.update({"site_pages": site_pages})
    return templates.TemplateResponse(request=request, name="admin/pages.html", context=ctx)


@router.get("/media", response_class=HTMLResponse)
async def admin_media(request: Request, db: Session = Depends(get_db)):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)

    content_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "static", "images", "content"))
    files = []
    if os.path.exists(content_dir):
        for fname in sorted(os.listdir(content_dir)):
            fpath = os.path.join(content_dir, fname)
            if os.path.isfile(fpath) and fname.lower().endswith((".jpg", ".jpeg", ".png", ".svg", ".webp")):
                files.append({
                    "name": fname,
                    "url": f"/static/images/content/{fname}",
                    "kb": round(os.path.getsize(fpath) / 1024, 1),
                })

    ctx = _common_ctx(request, db, admin, "media")
    ctx.update({"files": files, "notice": request.query_params.get("notice")})
    return templates.TemplateResponse(request=request, name="admin/media.html", context=ctx)


@router.post("/media/upload")
async def admin_media_upload(
    request: Request,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)

    safe_name = re.sub(r"[^a-zA-Z0-9._-]", "_", file.filename or "upload.jpg")
    content_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "static", "images", "content"))
    os.makedirs(content_dir, exist_ok=True)
    dest = os.path.join(content_dir, safe_name)
    data = await file.read()
    with open(dest, "wb") as f:
        f.write(data)
    return RedirectResponse(url=f"/admin/media?notice=Uploaded+{safe_name}", status_code=303)


@router.get("/contacts", response_class=HTMLResponse)
async def admin_contacts(request: Request, db: Session = Depends(get_db)):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)

    inquiries = db.query(ContactInquiry).order_by(ContactInquiry.created_at.desc()).all()
    advisories = db.query(AdvisoryRequest).order_by(AdvisoryRequest.created_at.desc()).all()
    ctx = _common_ctx(request, db, admin, "contacts")
    ctx.update({"inquiries": inquiries, "advisories": advisories})
    return templates.TemplateResponse(request=request, name="admin/contacts.html", context=ctx)


@router.get("/users", response_class=HTMLResponse)
async def admin_users(request: Request, db: Session = Depends(get_db)):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)

    users = db.query(AdminUser).order_by(AdminUser.id.asc()).all()
    logs = db.query(AdminLoginLog).order_by(AdminLoginLog.created_at.desc()).limit(30).all()
    ctx = _common_ctx(request, db, admin, "users")
    ctx.update({"users": users, "logs": logs, "notice": request.query_params.get("notice")})
    return templates.TemplateResponse(request=request, name="admin/users.html", context=ctx)


@router.post("/users/create")
async def admin_users_create(
    request: Request,
    username: str = Form(...),
    display_name: str = Form(...),
    role: str = Form("Editor"),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)

    uname = username.strip()
    if uname and not db.query(AdminUser).filter(AdminUser.username == uname).first():
        db.add(AdminUser(
            username=uname,
            display_name=display_name.strip() or uname,
            role=role,
            password_hash=hash_password(password),
            is_active=True,
        ))
        db.commit()
    return RedirectResponse(url="/admin/users?notice=User+created", status_code=303)


@router.get("/tools", response_class=HTMLResponse)
async def admin_tools(request: Request, db: Session = Depends(get_db)):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)

    ctx = _common_ctx(request, db, admin, "tools")
    ctx.update({"notice": request.query_params.get("notice")})
    return templates.TemplateResponse(request=request, name="admin/tools.html", context=ctx)


@router.post("/toggle-maintenance")
async def admin_toggle_maintenance(request: Request, db: Session = Depends(get_db)):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)

    s_map = get_settings_map(db)
    current = s_map.get("under_construction", "false") == "true"
    _set_setting(db, "under_construction", "false" if current else "true")
    referer = request.headers.get("referer") or "/admin/tools"
    sep = "&" if "?" in referer else "?"
    return RedirectResponse(url=f"{referer.split('?')[0]}?notice=UnderConstruction+updated", status_code=303)


@router.post("/delete-cache")
async def admin_delete_cache(request: Request, db: Session = Depends(get_db)):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)

    new_ver = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d%H%M%S")
    _set_setting(db, "cache_version", new_ver)
    referer = request.headers.get("referer") or "/admin"
    return RedirectResponse(url=f"{referer.split('?')[0]}?notice=Cache+cleared+(v{new_ver})", status_code=303)


@router.post("/maintenance-message")
async def admin_update_maintenance_msg(
    request: Request,
    maintenance_message: str = Form(...),
    db: Session = Depends(get_db),
):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)

    _set_setting(db, "maintenance_message", maintenance_message.strip())
    return RedirectResponse(url="/admin/tools?notice=Settings+saved", status_code=303)


@router.get("/backup-db")
async def admin_backup_db(request: Request, db: Session = Depends(get_db)):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)

    db_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "sumeru_enterprise.db"))
    if not os.path.exists(db_path):
        db_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "sumeru_enterprise.db"))
    return FileResponse(
        db_path,
        filename=f"sumeru_backup_{datetime.date.today().isoformat()}.db",
        media_type="application/octet-stream",
    )
