"""Build a static dist/ snapshot of the real Sumeru FastAPI public site for Netlify.

Uses Starlette/FastAPI directly (no httpx/TestClient needed) and an isolated
temporary SQLite database so sumeru_enterprise.db is never modified.
"""

import asyncio
import os
import shutil
import sys
import tempfile

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DIST_DIR = os.path.join(ROOT_DIR, "dist")
STATIC_SRC = os.path.join(ROOT_DIR, "app", "static")

PUBLIC_ROUTES = [
    "/",
    "/about",
    "/company",
    "/company/team",
    "/company/partners",
    "/company/quality",
    "/services",
    "/services/consulting",
    "/services/enterprise-solutions",
    "/services/information-management",
    "/services/outsourcing",
    "/services/professional-services",
    "/solutions",
    "/solutions/sap",
    "/solutions/business-intelligence",
    "/solutions/information-security",
    "/industries",
    "/industries/healthcare",
    "/industries/oil-gas",
    "/industries/manufacturing",
    "/industries/education",
    "/industries/textile-apparel",
    "/industries/logistics",
    "/resources",
    "/careers",
    "/contact",
    "/robots.txt",
    "/sitemap.xml",
]


async def _fetch_asgi(app, path: str) -> tuple[int, bytes]:
    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": "GET",
        "scheme": "https",
        "path": path,
        "raw_path": path.encode("utf-8"),
        "query_string": b"",
        "root_path": "",
        "headers": [(b"host", b"sumerutechnologies.com")],
        "client": ("127.0.0.1", 0),
        "server": ("sumerutechnologies.com", 443),
    }
    sent = False
    status_code = 500
    body_parts: list[bytes] = []

    async def receive():
        nonlocal sent
        if not sent:
            sent = True
            return {"type": "http.request", "body": b"", "more_body": False}
        return {"type": "http.disconnect"}

    async def send(message):
        nonlocal status_code
        if message["type"] == "http.response.start":
            status_code = message["status"]
        elif message["type"] == "http.response.body":
            body_parts.append(message.get("body", b""))

    await app(scope, receive, send)
    return status_code, b"".join(body_parts)


def main():
    tmp_dir = tempfile.mkdtemp(prefix="sumeru_netlify_")
    tmp_db = os.path.join(tmp_dir, "build.db")
    os.environ["DATABASE_URL"] = f"sqlite:///{tmp_db}"
    os.environ.setdefault("SUMERU_ADMIN_SECRET", "build-time-unused-secret")
    sys.path.insert(0, ROOT_DIR)

    try:
        import app.database as app_db
        import app.main as app_main

        app_db.init_db()

        if os.path.exists(DIST_DIR):
            shutil.rmtree(DIST_DIR)
        os.makedirs(DIST_DIR, exist_ok=True)

        # Copy all static assets (CSS, JS, images, SVGs, both videos)
        shutil.copytree(STATIC_SRC, os.path.join(DIST_DIR, "static"))

        async def render_all():
            for route in PUBLIC_ROUTES:
                status, body = await _fetch_asgi(app_main.app, route)
                if status != 200:
                    raise RuntimeError(f"Route {route} failed with HTTP {status}")
                if route == "/":
                    out_file = os.path.join(DIST_DIR, "index.html")
                elif route.endswith((".xml", ".txt")):
                    out_file = os.path.join(DIST_DIR, route.lstrip("/"))
                else:
                    out_dir = os.path.join(DIST_DIR, *route.strip("/").split("/"))
                    os.makedirs(out_dir, exist_ok=True)
                    out_file = os.path.join(out_dir, "index.html")
                with open(out_file, "wb") as f:
                    f.write(body)
                print(f"BUILT {route:36} -> {os.path.relpath(out_file, DIST_DIR)}")

        asyncio.run(render_all())
        print(f"DONE: Built {len(PUBLIC_ROUTES)} public routes into {DIST_DIR}")
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


if __name__ == "__main__":
    main()
