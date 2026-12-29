# Sumeru Local Handoff

> **Official SAP Partner & SAP License:** Sumeru Technologies LLC is an **official SAP partner** and holds an active **SAP license**, highlighted on the homepage (`#sap-partner` banner with local `sap.svg` logo), in the hero eyebrow, on `/solutions/sap`, and in structured SEO metadata — with no unverified partner tiers, awards, or metrics invented.

## Run & Admin URLs (Local Only)
- **Public Site (current local preview):** `http://localhost:5173/`
- **Start App (FastAPI / Uvicorn):** `python run.py` (default `http://127.0.0.1:8000` unless configured for port `5173`)
- **Admin Login:** `/admin/login` (linked subtly in the site footer as **Admin** with `rel="nofollow"`, e.g. `http://localhost:5173/admin/login`)
- **Admin Console Routes:**
  - Dashboard: `/admin`
  - Posts: `/admin/posts` (filterable: `all`, `sap`, `post`, `portfolio`, `page`)
  - Portfolios: `/admin/posts?filter_type=portfolio`
  - Media & Videos: `/admin/media`
  - Pages (searchable, paginated + Add Page): `/admin/pages`
  - SAP & Enterprise Job Listings: `/admin/jobs` (only `open` roles display on `/careers`)
  - Contact & Advisory Inquiries: `/admin/contacts`
  - Appearance (Administrator-only, real default theme & brand links): `/admin/appearance`
  - Users (search, role filters, bulk controls, password generator, email OTP): `/admin/users`
  - Tools, Maintenance & DB Backup (Administrator-only): `/admin/tools`
  - Settings / General (Administrator-only): `/admin/settings`
- **Public Key Pages:** `/`, `/solutions/sap`, `/careers`, `/about`, `/services`, `/contact`, `/robots.txt`, `/sitemap.xml`
- **Draft Brand-Kit Location:** `D:\OneDrive\Documents\Skydive\Sumeru-Brand-Kit`

> No credentials, password hashes, or secrets are included in this file. No real users or credentials were created or altered.

## What Was Built & Fixed
- **WordPress-Faithful Admin Console:** Classic dark `#1d2327` top bar and left sidebar with `#2271b1` active accent matching the live WP menu order (`Dashboard`, `Posts`, `Portfolios`, `Media`, `Pages`, `SAP & Jobs`, `Contact`, `Appearance`, `Users`, `Tools`, `Settings`).
  - **Posts (`/admin/posts`):** Categories & tags (`admin_post_meta`), search, category/date/type filters, and **bulk actions** (`publish`, `draft`, `delete`).
  - **Pages (`/admin/pages` & `/admin/pages/core/edit`):** Searchable, status-filtered, paginated list combining core routes and DB-backed pages, **Add Page** form, AND **safe live editing of core page content** (`page_overrides` table: SEO title/description, headline, subheadline, overview with **Reset to Default**).
  - **Media (`/admin/media`):** **Grid/List** view toggle, type (`image`/`video`), date (`YYYY-MM`), and filename search filters, validated upload (25 MB), inline previews, and Administrator-only **bulk delete**.
  - **Contact (`/admin/contacts`):** **Contact Form Definition editor** (heading, button label, service dropdown options — deduplicated up to 25, SLA note persisted in `site_settings`, with **Reset to Default**) wired live into **both** `/` and `/contact` with auto-escaping and server-side option validation on `/api/contact/submit`, alongside the Inquiries & Advisories inbox. *(Unsupported: arbitrary custom field builder, conditional logic, file attachments, and outbound contact-submission emails.)*
  - **Appearance (`/admin/appearance`):** Persisted default theme (`light`/`dark`), header CTA label, footer brand widget copy, and SAP partner note — clearly distinguishing unsupported WordPress/Elementor/PHP plugin features.
  - **Users (`/admin/users`):** Searchable directory (never exposes hashes), role filters with counts, **bulk actions** (activate/deactivate/role change with self-lockout/self-demotion protection), **Add New User** (with optional OTP email), **Generate Strong Password**, and **6-digit Email OTP** verification for admin password changes (HMAC-hashed, 10-min TTL, max 5 wrong attempts before lockout, 60-sec request cooldown, max 5 requests/hour per account, requester+target account binding, single-use replay protection).
  - **General Settings (`/admin/settings`):** Site title, tagline, logo/icon, Site URL, Home URL, administration email, membership toggle, new user default role, password-change email OTP toggle + live SMTP status, language, timezone, date/time formats, and SAP partner note.
  - **Gmail OTP Setup (Safe Local Steps — Still Unconfigured):** The user selected a Gmail account for OTP receipt, but **no Gmail credentials or addresses have been entered, saved, or tested** (all tests remain isolated and mocked). When ready to enable real OTP delivery locally:
    1. Enable **2-Step Verification** on the Google account and create a dedicated **App Password** (never use your regular Gmail password and never commit it to git).
    2. Set environment variables in your local shell (not in code or `.md` files):
       - `SUMERU_SMTP_HOST=smtp.gmail.com`
       - `SUMERU_SMTP_PORT=587` (STARTTLS; or `465` for SSL)
       - `SUMERU_SMTP_FROM=<your-gmail-address>`
       - `SUMERU_SMTP_USER=<your-gmail-address>`
       - `SUMERU_SMTP_PASSWORD=<16-char-google-app-password>`
    3. Restart the local server, then set **Administration Email Address** in `/admin/settings` (or the user's OTP email in `/admin/users`) to the recipient Gmail address.
    4. **Still unconfigured:** `SUMERU_SMTP_*` env vars, `SUMERU_ADMIN_SECRET` persistence across restarts, the chosen Gmail recipient inside the real DB's General Settings, and a real end-to-end delivery test. When unset, the admin fails closed and honestly reports SMTP is not configured.
- **Final Syntax/Compile & Isolated Regression (Passed):** `py_compile` (`8/8` Python files), Jinja2 parse (`19/19` templates), CSS brace balance (`custom.css`: `333` pairs, `sumeru.css`: `601` pairs), inline JS `node --check` (`6` templates), homepage hero/videos/controls/removed headline/footer Admin link, `10/10` public routes, `13/13` admin views (zero hash leaks), dynamic contact form validation (`400` on invalid option), OTP fail-closed without SMTP, and real `sumeru_enterprise.db` untouched (`admin_users = [('admin',)]`).
- **Disposable QA Fixture (Cleaned Up):** Temporary `:8099` server stopped (PID `23500`), `sumeru_qa_fixture.db` and `start_qa_instance.py` removed.
- **Latest QA Fixes Verified:** Fixed `.alert-error` / `.notice` wrapping (`display: block; overflow-wrap: anywhere;`) so the unconfigured-SMTP warning wraps cleanly at `1024px` without horizontal flex fragmentation. Stopped `/admin/pages/core/edit?slug=/` from prefilling the removed `"Technology That Moves Business Forward"` headline and added an explicit homepage note confirming unrelated SEO overrides cannot re-enable it.
- **Security Hardening:** Removed hardcoded fallback admin password and HMAC secret; added backward-compatible PBKDF2 hash verification (`salt$hex` + new `pbkdf2$260000$...`), 12-hour session expiry, HMAC-bound CSRF tokens on all admin POST forms, role-based access checks (`Administrator` vs `Editor`), upload validation/path-traversal guards, safe URL checks, and `Disallow: /admin/` in `/robots.txt`.
- **SAP Practice & Live-Site Parity:** Added factual coverage of Sumeru's official SAP partner status, **3 i's** quality credo (*Intelligence, Innovation, and Integrity*), **SUM'AI'RU** private AI for SAP landscapes, and **SAP Cloud ALM** / remote operations.
- **Hero Video Background & Cache Busting:** Displayed `Sumeru-Technologies.mp4` full-screen beneath the sticky header (`width: 100%; height: calc(100svh - var(--header-height, 54px)); object-fit: cover; object-position: center center;`) with zero dark side bars and no overlay scrim/canvas obscuring slide captions. On narrow/mobile screens (`<= 768px`), switches to `aspect-ratio: 16 / 9; height: auto;` to stay full-width without cropping captions. Placed the existing SAP-partner eyebrow (`<h1>`), supporting paragraph, and CTAs in `.hero-partner-band` immediately below the video. Kept the `"Technology that moves business forward."` headline removed. Preserved accessible **Unmute/Mute** (`#hero-sound-toggle`) and **Pause/Play** (`#hero-video-toggle`) controls (`muted` autoplay default, unmutes on click), `prefers-reduced-motion: reduce` fallback, and both original unmodified media files. Updated `templates/base.html` asset URLs to `?v=20261228-7-{{ site_settings.cache_version }}`.

## Test Results
- **Isolated Temporary-DB Test Suite (Passed):** Legacy & new PBKDF2 hashing, password complexity policy, all 9 public routes, auth gate, Editor RBAC restrictions, all 9 admin pages (zero hash leaks), CSRF `403` rejection, password generator API, General Settings save & `javascript:` URL rejection, SAP content CRUD reflection on `/solutions/sap`, job listing draft→open→delete lifecycle on `/careers`, and password change + re-login.
- **Admin Navigation, CSRF & Asset Audit (Passed):** 10 admin routes tested, 19 unique `/admin` nav links checked, 80 unique `/static/` assets returned HTTP `200`, all POST forms contain `csrf_token`, 0 issues found, zero hash leaks, real `sumeru_enterprise.db` untouched (`admin_users` = `[('admin',)]`).
- **Live `http://localhost:5173/` HTTP Check (Passed):** Verified `/` serves cache-busted `sumeru.css` and `custom.css` (`?v=20261228-3-20261207-5`, HTTP `200`) with `.section-video-showcase` layered above `.sap-ambient-flow-canvas` (`position: relative; z-index: 2;`), `scroll-margin-top` below the sticky header, hero Pause/Play toggle, reduced-motion fallback, and all 3 `<video>` tags `muted`.
- **Manual Admin QA (Isolated Temp Instance on `:8099`, Cleaned Up):** Logged in with temporary QA account, confirmed Login, Dashboard, Users & Security (including **Generate Strong Password** without submitting), General Settings, Job Listing form, and Media Library all rendered properly, then logged out. Temporary server stopped and scratch DB/launcher removed.

## Video Audio Issue (Flagged for Review)
Both supplied videos were preserved unchanged (`app/static/video/`):
- `Sumeru-SAP-LinkedIn.mp4` (`2,410,881` bytes): Embedded voiceover discusses *"statistical properties of the text it's exposed to"* — **unrelated** to the SAP Partner slides.
- `Sumeru-Technologies.mp4` (`2,404,714` bytes): Embedded voiceover discusses *"the air is thick with anticipation and the crowd is buzzing..."* — **unrelated** to the company slides.

All public and admin video players are configured **`muted` by default**, with a visible **Audio Note** on the homepage `#featured-videos` section. No audio was replaced.

## Limitations & Untested Gaps
- **Browser Visual Sign-Off Pending on `#featured-videos` & Hero:** Please reload `http://localhost:5173/#featured-videos` at `1024x576` and mobile width (plus reduced motion) to visually confirm both muted video cards and the Audio Note appear cleanly above Careers after the `z-index` fix.
- **No Automated Chrome DevTools Connection:** Chrome DevTools MCP could not connect because remote debugging is not enabled (`DevToolsActivePort` missing).
- **Session Secret Across Restarts:** Set `SUMERU_ADMIN_SECRET` in your environment so admin sessions persist across server restarts.
- **Empty Job Listings:** `/careers` intentionally shows no open positions until real SAP/enterprise roles are added and marked `open` in `/admin/jobs`.
- **Ambient Hero B-Roll:** Because `Sumeru-Technologies.mp4` has embedded light-theme slide text, exporting a text-free B-roll video later would provide a cleaner hero background.
- **Local Only:** Nothing was installed, deployed, committed, pushed, or posted externally.
