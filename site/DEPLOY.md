# Put the website on Cloudflare Pages

Nothing here has been done yet. It takes one person about half an hour, plus any wait for the domain. The site fits the
free plan (500 builds a month, 20,000 files; the site has about 250). The domain is the only cost.

## 1. Before you start

- Read the privacy and terms pages (`db/content/pages/`). They are drafts.
- Choose the site name, the developer name to show, and a contact email you are happy to publish.
- Buy a domain and add it to a Cloudflare account.
- Reset the Neon owner password (Neon console > Roles).

## 2. Make the read-only database login

The build must not use the owner login. In the Neon console, choose the `main` branch, open the SQL Editor and run
`db/site_reader.sql` with your own long password in place of `REPLACE_ME`. Then press **Connect**, choose the `main`
branch and the `site_reader` role, and copy the connection string.

## 3. Create the project

In the Cloudflare dashboard, open **Workers & Pages**, create an application, and choose **Pages** and then your Git
provider. When GitHub asks, give Cloudflare access to **only** this repository.

| Setting | Value |
| --- | --- |
| Production branch | `main` |
| Framework preset | Astro |
| Build command | `npm run build` |
| Build output directory | `dist` |
| Root directory (advanced) | `site` |

Add these variables for **Production**, before the first build:

| Variable | Value | Type |
| --- | --- | --- |
| `DATABASE_URL_READONLY` | the `site_reader` connection string | **Secret** (encrypt it) |
| `SITE_URL` | `https://yourdomain.com`, no slash at the end | Text |
| `SITE_NAME` | the name shown on every page | Text |
| `DEVELOPER_NAME` | the name on the legal pages | Text |
| `CONTACT_EMAIL` | your public contact address | Text |
| `ASTRO_TELEMETRY_DISABLED` | `1` | Text |

Leave `ADSENSE_CLIENT` and `GA4_ID` out for now. If a needed value is missing or still a placeholder, the build stops and
says which one, so an empty site can't be published. The Node version comes from `site/.nvmrc`.

**Saving this starts the first build, which puts the site online** at `<project>.pages.dev`. That address asks search
engines not to list it.

## 4. Settings after the first build

1. **Preview deployments:** set them to None (Settings > Builds). Preview builds would need the database login too.
2. **Build watch paths:** include `site/*`, so changes to the apps or API don't use up builds.
3. **Custom domain:** add your domain in the project's **Custom domains** tab.
4. **Deploy hook:** make one for `main`. It rebuilds the site after content changes. Treat its address like a password.
   It becomes `ASTRO_DEPLOY_HOOK` when the API is deployed; until then, use **Retry deployment** in the dashboard.

## 5. Check it

- The home page, a tool, a guide and the search page open on your domain.
- Contact and Privacy show the right name and email.
- `/robots.txt` names your domain, and `/made-up-page` shows the "page not found" page.
- Then add the domain in Google Search Console and submit `https://yourdomain.com/sitemap-index.xml`.

**To undo a bad release:** in Deployments, choose an earlier one and press **Rollback**.

Cloudflare now suggests Workers for new sites. Pages is still supported and is simpler for a site made only of files. The
same `dist` folder can move to Workers later.
