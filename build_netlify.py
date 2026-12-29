"""Render the public Sumeru site without starting FastAPI or exposing the DB."""
from datetime import date
from pathlib import Path
import shutil
from jinja2 import Environment, FileSystemLoader
from app.services.corporate_content import PAGES_DATA, CORPORATE_METADATA
from app.services.subdomain_enrichment import enrich_page_context

out = Path("netlify-public")
assets = Path("app/static")
env = Environment(loader=FileSystemLoader("templates"), autoescape=True)
aliases = {
    "/company/about": "/company", "/company/leadership": "/company/team",
    "/company/approach": "/about", "/company/careers": "/careers",
    "/company/offices": "/contact",
    "/solutions/data-governance": "/solutions/business-intelligence",
    "/solutions/specialized-suites": "/solutions/sap",
    **{"/resources/" + name: "/resources" for name in
       ("insights", "perspectives", "faqs", "downloads")},
}
routes = {**aliases, **{path: path for path in PAGES_DATA}}
for route, key in routes.items():
    data = dict(PAGES_DATA[key])
    if key != "/":
        data = enrich_page_context(key, data)
    template = env.get_template("index.html" if key == "/" else "inner.html")
    html = template.render(page_data=data, path_key=key, corporate_meta=CORPORATE_METADATA,
                           current_year=date.today().year, site_settings={}, open_jobs=[],
                           sap_posts=[], contact_options=["Consulting", "Enterprise Solutions",
                           "SAP", "Information Management", "Professional Services",
                           "Outsourcing", "Other"])
    html = html.replace('<a href="/admin/login" rel="nofollow">Admin</a>', '')
    html = html.replace('<form id="sumeru-contact-form" novalidate>',
                        '<form id="sumeru-contact-form" method="POST" name="inquiry" data-netlify="true">')
    folder = out / route.lstrip("/")
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "index.html").write_text(html, encoding="utf-8")

for name in ("css", "js", "images", "video", "fonts"):
    if (assets / name).is_dir():
        shutil.copytree(assets / name, out / "static" / name, dirs_exist_ok=True)

# Only change the published copy. The FastAPI version keeps its JSON API.
script = out / "static/js/sumeru.js"
js = script.read_text(encoding="utf-8")
start = js.index("const response = await fetch('/api/contact/submit'")
end = js.index("form.reset();", start)
js = js[:start] + """const response = await fetch('/', {
        method: 'POST',
        headers: {'Content-Type': 'application/x-www-form-urlencoded'},
        body: new URLSearchParams({'form-name': 'inquiry', ...formData}).toString()
      });
      const result = {detail: 'Unable to send. Please email info@sumerutechnologies.com.'};
      if (response.ok) {
        if (feedbackBox) {
          feedbackBox.className = 'form-feedback success';
          feedbackBox.textContent = 'Thank you. Your inquiry was submitted.';
          feedbackBox.style.display = 'block';
        }
        """ + js[end:]
script.write_text(js, encoding="utf-8")
print(f"Rendered {len(routes)} public URLs")
