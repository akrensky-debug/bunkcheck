# Deploying the API

The API runs on Railway (project `2e87618f-…`, service `api`, domain
`api-production-4a03.up.railway.app`) and deploys `main`. Before each deploy Railway runs
`python -m campfinder.migrate`, which applies any new files in `migrations/`. If a migration
fails, the deploy stops and the old version keeps running.

The database and sign-in are the Supabase project `cdzzmyambonhkhsoltfw` (us-east-1).

## Railway variables (service `api`)

| Variable | Value | Needed for |
|---|---|---|
| `SUPABASE_URL` | `https://cdzzmyambonhkhsoltfw.supabase.co` | All reads and writes, sign-in |
| `SUPABASE_SERVICE_KEY` | Supabase → Project Settings → API keys → `service_role` key (Legacy API keys tab) | All reads and writes, sign-in |
| `DATABASE_URL` | Supabase → Connect → Session pooler URI (port 5432), with the password in place of `[YOUR-PASSWORD]` and no brackets. Use a password of letters and digits only (see below) | Migrations |
| `FRONTEND_URL` | The Vercel address, no trailing slash | Share links, MCP links, CORS |
| `PUBLIC_API_URL` | `https://api-production-4a03.up.railway.app` | Icons in MCP metadata |
| `ANTHROPIC_API_KEY` | From the Anthropic console | The family agent |
| `KIT_ENCRYPTION_KEY` | `python -c "import os,base64;print(base64.urlsafe_b64encode(os.urandom(32)).decode())"` | The info kit |
| `CORS_ORIGINS` | Optional. Comma-separated; defaults to `FRONTEND_URL` and `http://localhost:3000` | Browser access |
| `RESEND_API_KEY` | Optional. Without it, email is logged, not sent | Email |
| `EMAIL_MODE` | Optional. `log` (default, sends nothing), `resend` or `off`. One switch for all email; the older `HOUSEHOLD_EMAIL_MODE` and `BOOKING_EMAIL_MODE` still work | Email |
| `BOOKING_CRON_SECRET` | Optional. Any long random string; turns on the registration reminder and alert cron endpoints | Registration reminders and alerts |
| `EMAIL_FROM` | With `EMAIL_MODE=resend`: the sender, on a domain verified in Resend. Default `Bunkcheck <hello@mail.bunkcheck.ai>` | All email |
| `OWNER_EMAIL_SIGNATURE`, `OWNER_REPLY_TO` | Optional. Sign-off and reply address for camp owner emails | Owner confirmation |
| `RESEND_WEBHOOK_SECRET`, `OWNER_FORWARD_TO`, `OWNER_UPDATES_FROM_MAIL` | Optional. Receive owners' replies through Resend and forward them to a person (`docs/owner-confirmation.md`) | Owner replies |
| `OWNER_OUTREACH_SECRET` | Optional. A long random string; turns on `POST /api/v1/internal/owners/outreach`, which previews and sends batches of owner emails; a send also needs a one-time code emailed to `OWNER_FORWARD_TO` (`docs/owner-confirmation.md`, "From a session"). Not the cron secret | Emails to camps |
| `OWNER_POSTAL_ADDRESS`, `OWNER_OUTREACH_DAILY_CAP` | The postal address in the footer of emails we start to camps (none go out without it), and the most of them in 24 hours (default 20) | Emails to camps |
| `OWNER_INBOUND_SECRET`, `OWNER_UPDATES_AUTO_APPLY` | Optional. Turn on the inbound hook for owners' emails; auto-apply stays off until Andrew says | Listing updates by email (`docs/owner-confirmation.md`) |
| `OPENAI_APPS_CHALLENGE`, `CHATGPT_WIDGET_DOMAIN` | From the OpenAI dashboard, when submitting the ChatGPT app | ChatGPT app review |

Never paste a key or password into a chat. Put it straight into Railway.

Give the database a password of letters and digits only. In a URL, `@ # / ? %` change
what the address means, so a password with them must be written as `%40 %23 %2F %3F %25`.
Left as they are, the address can't be read and every deploy stops at the migrate step with
`Could not connect to the database (ValueError)`. A wrong password fails with a different
error. To change it: Supabase → Project Settings → Database → Reset database password, then
paste the new Session pooler URI into Railway. Nothing else uses this password: the API reads
and writes through `SUPABASE_SERVICE_KEY`.

`KIT_ENCRYPTION_KEY` cannot be changed once families have saved an info kit: the old kits
would no longer decrypt. Keep a copy in the password manager.

`AUTH_JWKS_URL` and `AUTH_JWT_ISSUER` are not read by `main` yet. They can stay; they are
used once sign-in is checked locally instead of by asking Supabase.

## Scheduled jobs

One Railway cron service (`cron`, image `curlimages/curl`, schedule `5 * * * *`) calls

    POST https://api-production-4a03.up.railway.app/api/v1/internal/cron/tick
    X-Cron-Secret: ${{api.BOOKING_CRON_SECRET}}

every hour. The API decides what is due (`campfinder/jobs/tick.py`): registration alerts and the
removal of unused guest families (`campfinder/services/guest_cleanup.py`) every hour; registration reminders and household morning digests at 7am, household evening
reminders at 6pm, in `REMINDER_TZ` (default America/New_York). On Monday and Tuesday mornings (5 to 11am) each tick also re-reads the next 40 camps' own pages for the date registration opens (`campfinder/watch`; regions in `WATCH_REGIONS`, default `Providence, RI;Boston, MA`). When the day's pass is done, one email to `OWNER_FORWARD_TO` lists the dates found, each with a link to put it on the calendar. It needs `ANTHROPIC_API_KEY`. Every job records what it sent,
so a repeated tick sends nothing twice. Nothing is emailed while `EMAIL_MODE=log`.
Try it by hand with `?dry_run=true`, or `python -m campfinder.jobs.tick --dry-run`.

## Supabase settings

- Google sign-in (optional): the "Continue with Google" button appears on `/signin` by itself
  once Google is on in Supabase; nothing to deploy. To turn it on:
  1. Google Cloud Console, APIs & Services: set up the OAuth consent screen (app name
     Bunkcheck, support email, scopes `openid`, `email`, `profile` only).
  2. Credentials, Create credentials, OAuth client ID, Web application. Authorized redirect URI:
     `https://cdzzmyambonhkhsoltfw.supabase.co/auth/v1/callback`.
  3. Supabase, Authentication, Sign In / Providers, Google: paste the client ID and secret, Save.

  A parent who already signs in by email and then uses Google with the same address reaches the
  same account: Supabase links identities with the same verified email to one user
  (https://supabase.com/docs/guides/auth/auth-identity-linking).

- Apple sign-in (later, issue 203): `/signin` shows "Continue with Apple" greyed out with "Apple
  sign-in is coming soon" until `NEXT_PUBLIC_APPLE_SIGNIN=on` is set on Vercel. Turn Apple on in
  Supabase first, then set the variable and redeploy.

- Authentication → Sign In / Providers: Email on.
- Authentication → URL Configuration: Site URL is the Vercel address; add `<Vercel>/signin`
  and `http://localhost:3000/signin` to the redirect URLs.

## The admin page

`/admin` on the app's own address (`frontend-camp-finder.vercel.app/admin`) shows what has come
in: the waitlist, camp submissions, listing claims, registration alerts and a week of usage. It
only reads. While www is the hand-raiser it sends people to the home page there, because nobody can
sign in.

An account is an admin when Supabase says so. The person signs in on the app once, so the
account exists, then in Supabase, SQL Editor:

    update auth.users
    set raw_app_meta_data = coalesce(raw_app_meta_data, '{}'::jsonb) || '{"bunkcheck_admin": true}'::jsonb
    where email = 'the-address@example.com';

To take it away, run the same with `false`. Both take effect on the next page load. Nothing in
Railway or Vercel changes. Rules and the route's entry are in `docs/security.md`.

## Check a deploy

A failed deploy leaves the previous version running, so `/health` stays green while `main`
never ships. From 27 October to 13 November 2026 every deploy failed this way and nothing
looked wrong. After merging anything under `campfinder/` or `migrations/`, check that it
shipped:

- Railway → `api` → Deployments: the newest one is `SUCCESS` on the commit you merged.
- `https://api-production-4a03.up.railway.app/health` returns OK.
- The Railway deploy log shows `applied 0001_base.sql` … on the first deploy and
  `nothing to apply` after.
- `python -m campfinder.migrate --status` (with `DATABASE_URL` set locally) lists every
  migration as applied.

Do not run `python -m campfinder.seed.generate` against this database: it inserts fake camps.

## The hand-raiser on www, the app at its Vercel address (added 18 November 2026)

**www is open since 29 December 2026.** `NEXT_PUBLIC_HANDRAISER_HOSTS=none` is set in Vercel
(Production), so www runs the whole app. The rest of this section describes www with that variable
removed, which is how you close it again.

One codebase and one Vercel project serve two addresses. The host decides what a visitor sees.

| Address | What it shows |
| --- | --- |
| `www.bunkcheck.ai` | The hand-raiser page at `/`. The parent app's own pages (`/search`, `/summer`, `/household`, `/kit`, `/registrations`, `/signin`, `/activities`) send people back to `/`. |
| `frontend-camp-finder.vercel.app`, every Vercel preview, localhost | The whole app. Search engines are told not to index it. |

`frontend-camp-finder.vercel.app` is the project's own free Vercel address. It is where the app
lives while www is the hand-raiser. The API already accepts it (`CORS_ORIGINS` on Railway).

Vercel previews (`frontend-git-<branch>-camp-finder.vercel.app`) talk to the production API: a
Vercel build with no `NEXT_PUBLIC_API_URL` uses it (`frontend/next.config.js`), and the API accepts
preview addresses (`CORS_ORIGIN_REGEX`). So a preview shows real camps, and anything done on it
(a guest family, a chat, a sign-up) is real data. Delete test families from the account page.

What keeps working on www: camp pages, the links already emailed to camps and parents (`/owners`,
`/alerts`, `/share`, `/inquiries`, `/join`), the for-camps pages, `/connect`, `/mcp` and the legal
pages. The rules are in `frontend/lib/site-mode.ts` and `frontend/middleware.ts`.

The hand-raiser saves an email, an optional town and the kids' ages to `hand_raisers`
(`POST /api/v1/hand-raisers`, `campfinder/services/hand_raisers.py`). It sends no email.

### A nicer address later: dev.bunkcheck.ai (optional)

Adding the domain in Vercel asked for a paid plan on 18 November 2026, so it is not set up.
The code already treats `dev.bunkcheck.ai` as an app host, and the API already accepts it. To
turn it on:

1. **Vercel**, project `frontend`, Settings, Domains: add `dev.bunkcheck.ai`.
2. **DNS** for bunkcheck.ai: add the record Vercel shows, normally `CNAME dev cname.vercel-dns.com`.
3. **Supabase**, Authentication, URL Configuration: add `https://dev.bunkcheck.ai/signin` to the
   redirect URLs, or sign-in links from dev bounce back to www.

### Opening the app on www

Set `NEXT_PUBLIC_HANDRAISER_HOSTS=none` in Vercel (Production) and redeploy. www then runs the
whole app. To put the hand-raiser back, remove the variable and redeploy.
`NEXT_PUBLIC_NOINDEX_HOSTS` lists the hosts search engines should skip.

Sign-in needs one more thing: in **Supabase**, Authentication, URL Configuration, add
`https://www.bunkcheck.ai/signin` to the redirect URLs and set the Site URL to
`https://www.bunkcheck.ai`. Without it, sign-in links sent from www land on the Vercel address.

### Search engines and page views

- `www.bunkcheck.ai/sitemap.xml` lists the public pages and every listed camp. The camps come from
  `GET /api/v1/sitemap/camps`, and the file is rebuilt at most every ten minutes. Submit it once in
  Google Search Console; Google rereads it on its own.
- Page views go to `analytics_events` as `page_view`, with the path and the host. Count real traffic
  with `properties->>'host' = 'www.bunkcheck.ai'`; previews write to the same table. Which pages
  count is a named list, `frontend/lib/page-path.js`, so no private link is ever recorded.
