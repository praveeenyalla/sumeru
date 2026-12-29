# Sumeru Continuation Prompt

You are resuming local-only work on the **Sumeru Technologies** FastAPI + SQLite + Jinja2 website and WordPress-faithful admin console.

> **Official SAP Partner & SAP License:** Sumeru Technologies LLC is an **official SAP partner** holding an active **SAP license**. This is highlighted prominently on the homepage (`#sap-partner` banner), hero eyebrow, `/solutions/sap`, admin dashboard badge, and SEO JSON-LD — keep future copy strictly factual without inventing partner tiers, awards, or metrics.

## Project & Reference Locations
- **Workspace / Repo:** `D:\sumeru`
- **Local Handoff:** `D:\sumeru\LOCAL_HANDOFF.md`
- **Draft Brand Kit:** `D:\OneDrive\Documents\Skydive\Sumeru-Brand-Kit`
- **Local Preview URL:** `http://localhost:5173/` (admin: `http://localhost:5173/admin/login`, also linked subtly as **Admin** in the site footer with `rel="nofollow"`)
- **Primary Live Reference Site:** `https://sumerutechnologies.com` (read-only; never modify)
- **Real SQLite DB:** `D:\sumeru\sumeru_enterprise.db` (do NOT modify real users, credentials, or data during testing)
- **Media Videos (preserved originals):**
  - `D:\sumeru\app\static\video\Sumeru-Technologies.mp4` (`2,404,714` bytes)
  - `D:\sumeru\app\static\video\Sumeru-SAP-LinkedIn.mp4` (`2,410,881` bytes)

## Strict Constraints (Do NOT Violate)
- Work **locally only**: no deployment, publishing, external posting, or live-site mutations.
- **No software installations**; use existing dependencies (`requirements.txt`).
- **No hardcoded secrets/credentials**, no exposure of password hashes or plaintext OTPs in DB, logs, or responses.
- **Do NOT create or change real users/credentials** in `D:\sumeru\sumeru_enterprise.db`. Use an isolated temporary copy of the DB + throwaway test accounts for all functional/security tests, and delete the temp fixture afterward.
- **Do NOT send real emails** (use mocked SMTP only in tests).
- **Do NOT alter or replace audio** in the two supplied `.mp4` files.
- **Preserve existing uncommitted changes** (including `sumeru-css-buffer-backup.css`, `app/static/css/sumeru.css`, `app/static/js/sumeru.js`, `templates/base.html`, `templates/index.html`, `app/static/css/custom.css`).

## Completed & Verified Work
1. **Public Site & Hero Video:**
   - Full-viewport `Sumeru-Technologies.mp4` hero stage (`height: calc(100svh - var(--header-height, 54px)); object-fit: cover; object-position: center center;`), switching to `aspect-ratio: 16 / 9; height: auto;` on `<= 768px` (no dark side bars, no overlapping copy panel).
   - Previously removed `"Technology that moves business forward."` headline stays **absent**; existing SAP-partner eyebrow (`SUMERU TECHNOLOGIES · OFFICIAL SAP PARTNER · EST. 1994`) is the semantic `<h1>` inside `.hero-partner-band` immediately below the video alongside supporting copy and CTAs (`Explore practices`, `Schedule advisory`, `Watch both videos ↓`).
   - Accessible **Unmute/Mute** (`#hero-sound-toggle`) and **Pause/Play** (`#hero-video-toggle`) controls (`muted` autoplay default, unmutes on user click) and `prefers-reduced-motion: reduce` fallback.
   - `#featured-videos` section displays **both** videos with `controls muted`, download fallbacks, and an **Audio Note** flagging that both embedded voiceover tracks are unrelated to the slides. Fixed stacking (`position: relative; z-index: 2;`) and `scroll-margin-top` above `.sap-ambient-flow-canvas`.
   - Adapted missing live-site content: **3 i's** (*Intelligence, Innovation, and Integrity*), **SUM'AI'RU** private AI for SAP landscapes, and **SAP Cloud ALM / remote ops**.
   - On-page SEO wired to `site_settings` (`<html lang>`, `<title>`, meta descriptions, OG/Twitter tags, JSON-LD `Organization`, `Disallow: /admin/` in `/robots.txt`).
   - Current asset cache-bust revision in `templates/base.html`: `?v=20261228-7-{{ site_settings.cache_version }}`.
   - Footer includes subtle `<a href="/admin/login" rel="nofollow">Admin</a>`.
   - `29/29` public routes verified HTTP `200`.

2. **WordPress-Faithful Admin Console (`app/routers/admin.py`, `templates/admin/*`):**
   - Classic dark `#1d2327` top bar and left sidebar (`#2271b1` active accent), menu order: **Dashboard → Posts → Portfolios → Media → Pages → SAP & Jobs → Contact → Appearance → Users → Tools → Settings**.
   - **Posts (`/admin/posts`):** Categories & tags (`admin_post_meta`), search, category/date/type filters, and CSRF-protected bulk actions (`publish`, `draft`, `delete`).
   - **Pages (`/admin/pages` & `/admin/pages/core/edit`):** Searchable, status-filtered, paginated list (25 core routes + DB-backed pages), **Add Page**, and **safe live editing of core page content** (`page_overrides` table, auto-escaped, wired into `app/routers/web_pages.py`, with **Reset to Default**).
   - **Media (`/admin/media`):** Grid/List view toggle, type (`image`/`video`), date (`YYYY-MM`), and filename search filters, validated upload (25 MB cap, path-traversal guards), inline previews, and Admin-only bulk delete.
   - **SAP & Jobs (`/admin/jobs`):** Full CRUD (`draft`, `open`, `closed`); only `open` roles display on `/careers` (intentionally empty until real SAP roles are added).
   - **Contact (`/admin/contacts`):** **Contact Form Definition editor** (persisted in `site_settings`: heading, button label, service options, SLA note) plus Inquiries & Advisories inbox.
   - **Appearance (`/admin/appearance`):** Persisted `default_theme` (`light`/`dark`), `header_cta_label`, `footer_description` (wired into `base.html`), `sap_partner_note`, and explicit table distinguishing unsupported WP/Elementor/plugin features.
   - **Users & Security (`/admin/users`):** Safe directory (no hashes), search, role filters with counts, bulk controls (self-lockout/self-demotion guarded), **Generate Strong Password** (`/admin/api/generate-password`), and **6-digit Email OTP** verification (`app/services/email_otp.py`, `admin_password_otps`, `admin_user_profiles`).
   - **General Settings (`/admin/settings`):** Site title, tagline, logo/icon, Site URL, Home URL, administration email, membership toggle (closed by default), default user role, OTP toggle + live SMTP status, language, timezone, date/time formats, SAP partner note.
   - **Tools (`/admin/tools`):** Maintenance mode toggle/message (`503` for visitors), cache purge, and SQLite backup download.

3. **Security Hardening & Isolated Tests (Passed):**
   - Removed hardcoded fallback admin password & HMAC secret; backward-compatible PBKDF2 hashing (`salt$hex` + new `pbkdf2$260000$...`), 12-hour session expiry, HMAC-bound CSRF on all admin POST routes, role-based access control (`Administrator` vs `Editor`).
   - OTP 10-point security suite passed (fail closed without SMTP, CSRF `403`, Editor role checks, 60s cooldown, hourly 5/hr cap, requester+target account binding, 5-attempt lockout, expiration rejection, single-use replay rejection, no plaintext OTP/password in DB/logs/responses).
   - Final syntax/compile & isolated regression passed: `py_compile` (`8/8`), Jinja2 (`19/19`), CSS braces (`custom.css` `333`, `sumeru.css` `601`), inline JS `node --check` (`6` templates), homepage hero/controls/footer Admin link, `10/10` public routes, `13/13` admin views (no hash leaks), dynamic contact validation, and OTP fail-closed.
   - Real `sumeru_enterprise.db` untouched (`admin_users = [('admin',)]`).
   - Latest QA fixes verified in isolated temp DB: fixed `.alert-error`/`.notice` flex fragmentation on `/admin/users` (`display: block; overflow-wrap: anywhere;`) and stopped `/admin/pages/core/edit?slug=/` from prefilling the removed `"Technology That Moves Business Forward"` headline (confirmed saving SEO overrides on `/` cannot restore it).
   - Temporary `:8099` QA fixture stopped and deleted (`sumeru_qa_fixture.db` and `start_qa_instance.py` removed).

## Unfinished Work, Gaps & Next Steps (Do NOT Claim Done)
1. **Dynamic Contact Form Wiring — COMPLETED:** `/admin/contacts` form definition (`contact_form_heading`, `contact_form_button`, `contact_service_options` deduped up to 25, `contact_sla_note`, plus **Reset to Default**) is now wired live into both `/` and `/contact` with auto-escaping and server-side option validation on `/api/contact/submit`. *(Unsupported: arbitrary custom field builder, conditional logic, file attachments, and outbound contact auto-responders.)*
2. **Real Browser Visual Verification:** Automated Chrome DevTools visual checks could not run previously because Chrome remote debugging (`DevToolsActivePort`) was disabled. Visually check `http://localhost:5173/` (hero full-screen at desktop + narrow mobile, `#featured-videos`, reduced motion, footer **Admin** link) if remote debugging is enabled.
3. **IDE Buffer Diagnostic Check:** Earlier, the IDE showed a stale `"} expected"` at `app/static/css/custom.css` line `2462` while the saved file on disk is `2,330` lines (`333` balanced `{}` pairs, valid CSS). Revert/reload the stale editor tab from disk if it reappears.
4. **Gmail SMTP & Secret Environment Configuration (Still Unconfigured):** The user selected a Gmail account for OTP receipt, but **no Gmail credentials or email addresses were accessed, entered, saved, or tested**. When the user enables it locally, they should create a Google **App Password** (with 2-Step Verification; never the regular password and never committed to code) and set these env vars externally:
   - `SUMERU_ADMIN_SECRET` (persistent session & OTP HMAC secret across restarts)
   - `SUMERU_SMTP_HOST=smtp.gmail.com`
   - `SUMERU_SMTP_PORT=587` (STARTTLS; or `465` for SSL)
   - `SUMERU_SMTP_FROM=<gmail-address>`
   - `SUMERU_SMTP_USER=<gmail-address>`
   - `SUMERU_SMTP_PASSWORD=<google-app-password>`
   - Still unconfigured: all `SUMERU_SMTP_*` env vars, `SUMERU_ADMIN_SECRET`, the recipient Gmail address in real DB `/admin/settings` (or per-user profile), and any real end-to-end send test. Until configured, `/admin/users` fails closed and reports SMTP is not configured.
5. **Known Video Audio Issue:** Both original `.mp4` files have unrelated voiceover tracks (left untouched and muted by default with an Audio Note). If the user supplies replacement audio or text-free hero B-roll later, swap them carefully while preserving controls.
6. **Intentionally Unsupported WP Features:** Elementor drag-and-drop builder, PHP theme editor/marketplace, WP plugin installer, drag-and-drop widget areas, public self-registration, CSV inquiry export, rich-text editor, and 2FA are **not** implemented.

## Suggested First Action When Resuming
Read `D:\sumeru\LOCAL_HANDOFF.md`, run `git status -s` in `D:\sumeru`, and ask the user which next item they want prioritized (e.g., wiring the dynamic Contact Form Definition to the public site, addressing browser visual QA feedback, or adding CSV export for inquiries).
## Latest in-flight status (2026-12-28 16:51)
Read the current Antigravity thread first. Contact-form wiring is in flight; final isolated compile/regression is queued, followed by visual QA fixes and fixture cleanup. Do not assume these finished. The user already prioritized them; continue autonomously within the constraints above.
Manual isolated QA found the SMTP-unconfigured warning overflows its card at 1024px. The homepage core editor prefilled the previously removed headline; verify an unrelated save cannot restore it visibly. A temporary loopback server on 8099 and scratch DB need cleanup after QA. No real DB, credentials, email or deployment.