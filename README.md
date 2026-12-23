# Utility apps hub

A wiki-first content site with about 100 small utility apps on top. The full plan, with costs,
policy risks and build prompts, is the Claude Doc "Utility apps hub: infrastructure plan".

| Folder | What it is | Runs on |
| --- | --- | --- |
| `db/` | Postgres schema (3 migrations) and dev sample data | Neon project `utility-apps-hub` (aws-us-east-1) |
| `api/` | FastAPI: app endpoints, admin CRUD, publish to CDN, RevenueCat webhook, scheduled refresh | Google Cloud Run, us-east4 |
| `site/` | Astro wiki site, static HTML, built from published rows | Cloudflare Pages |
| `admin/` | React + Vite admin CRM | Cloudflare Pages behind Cloudflare Access |
| `flutter/` | `hub_core` and `hub_reminders` shared packages, `app_template`, and the apps `long_weekends`, `meeting_time`, `golden_hour`, `moon_calendar`, `work_days` and `print_size` (analyze and tests run in CI) | each app |

## State on 22 Dec 2026

- **Neon:** all 18 tables exist on the `main` branch, which holds the six topics, six guides and four site pages, with no sample rows. A `dev` branch holds the sample rows
  in `db/seed_dev.sql` plus all six real topics below (208 pages, 255 data tables), for testing.
- **API:** 16 tests pass against a real Postgres (CI starts one; without `TEST_DATABASE_URL` the 10 database tests are
  skipped). Not run against Neon yet: the cloud workspace can't reach the Postgres port the API needs.
- **Site:** 247 pages from a local copy of the data, no broken internal links; tools and search checked in a browser.
  With no database set, it still builds the static pages.
- **Admin:** overview with what needs attention, search and paging, forms with undo and history, related pages, app
  settings and keys, tool content, CSV import, feedback inbox, activity log, publish history and rollback. Checked in a
  browser against the running API and a local Postgres.
- **Guides and site pages:** `db/content/` holds six guides plus about, contact, privacy and terms, loaded by
  `db/importers/content_import.py`. `test_content.py` rechecks the guides' figures. The importer never overwrites a page
  edited in the admin. **The privacy and terms texts are drafts: read them, and get advice if you need it.**
- **Added later on 22 Dec:** CSV import for data tables (admin and API), a static search page with its own index, and `llms.txt` for AI search tools.
- **First real topic, Public holidays:** `db/importers/holidays_import.py` builds 20 country pages (US, UK, Ireland, Canada,
  Australia, New Zealand and 14 European countries) with 2027 and 2028 holiday tables, from the open-source `holidays`
  library (MIT). Load it with `python holidays_import.py --years 2027 2028 --database-url <dev branch URL>`.
- **Long weekend planner** at `/tools/long-weekend-planner` (runs in the browser) and the first hero app,
  `flutter/apps/long_weekends`, using the same planner logic (tested in Python and, in CI, in Dart).
- **Second topic, Time zones:** `db/importers/timezones_import.py` builds 55 city pages (time zone, UTC offset,
  2027 clock changes, time differences) from the IANA database in Python. A **meeting planner** tool at
  `/tools/meeting-planner` and the second hero app, `flutter/apps/meeting_time`.
- **Third topic, Sunrise and sunset:** `db/importers/sun_import.py` builds 55 city pages (sunrise, sunset, day length
  and golden hour on the 1st and 15th of each month, longest and shortest day) from `sun_calc.py` and GeoNames
  coordinates. A **golden hour calculator** at `/tools/golden-hour-calculator` and the third hero app,
  `flutter/apps/golden_hour`. Python, JavaScript and Dart use the same solar formulas and agree to the minute.
- **Fourth topic, Moon phases:** `db/importers/moon_import.py` builds 12 month pages for 2027 (every main phase in
  UTC, New York, London and Sydney time, with full moon names, Harvest Moon and Blue Moon rules) from PyEphem,
  plus phase lists for 2026 to 2028, because the calendar needs the new moon either side of each night.
  A **moon phase calendar** at `/tools/moon-phase-calendar` and the fourth hero app, `flutter/apps/moon_calendar`.
- **Fifth topic, Week numbers and working days:** `db/importers/workdays_import.py` builds 20 country pages (working
  days in each month of 2027 and 2028) and a week number page for each year, from the same `holidays` library.
  A **working days calculator** at `/tools/working-days-calculator` and the fifth hero app, `flutter/apps/work_days`.
  Python, JavaScript and Dart use the same rules. Holiday dates cover 2026 to 2028, national holidays only. Load Public
  holidays first, so that each country's two pages link to each other.
- **Sixth topic, Paper sizes:** `db/importers/paper_import.py` builds 44 pages (ISO A and B, envelopes, US, architectural
  and photo sizes, with pixels at six resolutions) from published standard sizes. A **print size calculator** at
  `/tools/print-size-calculator` and the sixth hero app, `flutter/apps/print_size`.
- **Android builds:** all six apps have an `android/` project and starter data in `assets/hub`, so they work offline
  before the hub is live. See `flutter/README.md` for how to build them and what to change before release.
- **Checks on pushes to `main` and on pull requests** (`.github/workflows/ci.yml`): API and importer tests, site and admin builds, and
  `flutter analyze` plus `flutter test` for the Flutter package, the app template and all six apps. No deploys, no secrets.
- Nothing is deployed, and no Cloudflare, Google Cloud or RevenueCat account was made.

## Settings that matter

- **Putting the website online:** follow `site/DEPLOY.md`. On Cloudflare, the build stops if a needed setting is missing.
- **API:** the admin is locked unless Cloudflare Access is configured or `ENV=dev`. Leave `ENV` unset in production, and
  set `ADMIN_ORIGIN` to the admin's address. In Access, let `OPTIONS` requests to the API through, or the browser's
  first check fails and the admin can't load anything.
- **Publishing** goes to R2, or to a folder with `PUBLISH_DIR` for local tests. With neither, the admin says so. Every
  version is kept, and the Publish screen can bring one back.
- **Site build:** `SITE_NAME`, `DEVELOPER_NAME` and `CONTACT_EMAIL` fill the about, contact, privacy and terms pages.
  AdSense loads only when its ID is set, with consent denied by default in the EEA, UK and Switzerland.

## What you set up (your accounts)

1. **Domain:** buy one .com and add it to Cloudflare (free plan).
2. **GitHub:** a private repo with these four folders.
3. **Neon:** in the console, open `utility-apps-hub`, press Connect, copy the **pooled** connection string (for the API)
   and make a read-only role for the site build.
4. **Cloudflare:** an R2 bucket `hub-cdn` on `cdn.yourdomain`, two Pages projects (`site/`, `admin/`), and an Access
   application on `admin.` and `api.yourdomain/admin/*` that allows only your email.
5. **Google Cloud:** a project with billing on (the free tier still needs a card), deploy `api/` to Cloud Run in
   us-east4 with the secrets from `api/.env.example`, and Cloud Scheduler for live datasets.
6. **AdSense / AdMob / Firebase / RevenueCat:** when the first pages and the first hero app are ready.

## Run locally

```
# API
cd api && python -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
cp .env.example .env   # paste the dev branch's pooled connection string
uvicorn app.main:app --reload --port 8080   # docs at http://localhost:8080/docs

# Site
cd site && npm install && DATABASE_URL_READONLY=... npm run build

# Admin (uses the local API through the Vite proxy)
cd admin && npm install && npm run dev
```

## Rules the code relies on

- Topic slugs must not be `guides`, `tools`, `apps`, `about`, `contact`, `privacy` or `terms` (those are site routes).
- Only rows with `status = 'published'` reach the site or the apps.
- Pro is granted only by the RevenueCat webhook, never by the app.
- Each app gets its own privacy page at `/apps/<slug>/privacy` naming the app and the developer (set `DEVELOPER_NAME`).
- Set `ASTRO_TELEMETRY_DISABLED=1` in the site build.

## Next build steps

1. Run the API against the `dev` branch from a machine that can reach Neon's Postgres port, and connect the admin to it.
2. Try all six apps on a phone, then add each app's Firebase files.
3. Put the website on Cloudflare Pages (`site/DEPLOY.md`). Neon's `main` branch already holds the six topics, guides and site pages.
4. Decide whether reminders stay free: the first plan had them in Pro. They are free now, as Pro is not on sale yet.
5. Per-topic sitemaps once there are enough pages.
