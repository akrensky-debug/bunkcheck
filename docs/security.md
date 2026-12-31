# Security and abuse protection

Owner: the security session, for Andrew. Written 13 November 2026 from `main` at `73f79d8`, the
live site's response headers and the Supabase security advisor for the `bunkcheck` project, all
read that day.

This doc covers how the product can be attacked or abused and what stops it. The security
program, admin accounts, key handling and the breach plan are in
[`docs/legal/security-and-breach.md`](legal/security-and-breach.md) (PR #56). This doc doesn't
repeat them.

## The short version

- **The biggest risk was our Anthropic bill.** Anyone could make a guest family without signing
  in and script the assistant without limit, up to ten Opus calls per message. PR #78
  caps it: per address, per family, per day, and for everyone.
- **Every per-IP limit could be skipped** by sending a new `X-Forwarded-For` header each time.
  PR #77 reads only the header Railway sets.
- **Anyone could mark any camp "Claimed by the camp"** with their own email address, and the
  same request removed a "Verified by our team" mark. Fixed: a claim's code now goes only to an
  address the camp published (`campfinder/services/claims.py`). Nobody had used the hole; the
  live project had no claims on 16 November 2026.
- Family data holds up. Guest family ids are random 122-bit UUIDs. Every family route checks
  access. Every link token carries at least 128 random bits, and share and invite tokens are
  stored only as hashes. Row-level security is on for every table, and the public roles reach
  none of them.

## Threat model

**What we protect, in order:** the info kit (medical, allergy, insurance, pickup people), the
rest of a family's data, the trust marks on camp listings, our sending domain's reputation, and
our spend on Anthropic, Railway and Supabase.

**Who would try:**

1. **Someone after free AI.** The cheapest attack on us and the most likely. A script makes guest
   families and chats. It needs nothing but our public API address.
2. **A competitor or prankster after a listing.** Claims a camp, floods submissions, or files
   questions to a camp.
3. **Someone after one family's data.** An ex-partner, a curious co-parent, a stranger with a
   forwarded link. They hold at most a link or an invite, never the database.
4. **Bots.** Credential stuffing on sign-in, junk in open forms, scraping the camp data.

**What they can reach:** the API on Railway (public, CORS limited to our site and addresses shaped like our Vercel
previews, no cookies), the
site on Vercel, the three MCP endpoints, and the Activity API with a partner key. Supabase is
reached only by the backend with the service key; the browser's anon key is used for sign-in and
reaches no table.

**Not in scope here:** someone holding an admin account or the service key. That is the legal
doc's ground.

## Every public route

Auth terms:

- **Guest or member** means anyone holding the family's id while it is a guest family; once saved
  to an account, the owner and the members whose role allows it (`campfinder/auth.py`).
- **Link** means the token in the URL is the key.
- **Secret** means a shared secret header compared in constant time.

Limits marked *new* come from #77 and #78. Everything else is on `main` today.

### The assistant and families

| Route | Auth | Limit | Abuse case |
| --- | --- | --- | --- |
| `POST /api/v1/families` | None | *New:* 10 an hour and 30 a day per IP | Mint guest families to multiply AI allowance |
| `POST /api/v1/agent/chat` | Guest or owner and co-parents | *New:* 20 a minute per IP, 6 per family; daily spend caps (below) | Free Opus calls on our bill |
| `GET, DELETE /families/{id}`, `GET /me/family`, `GET /me/families` | Guest or member; delete is owner only | None | Reading or deleting a family needs its id or an account |
| `POST /families/{id}/claim` | Signed in | None | Saving someone else's guest family needs its id |
| `GET /families/{id}/export` | Owner | None | None beyond the id |
| `POST /families/{id}/calendar/reset`, `/me/calendar/reset` | Owner and co-parents; member | None | None |
| `GET /calendar/{token}.ics`, `/calendar/member/{token}.ics` | Link, 128 bits | None | Guessing is infeasible; tokens appear in HTTP logs |
| Brief, board, picks, week, tasks, audit, household, members (22 routes under `/families/{id}/`) | Guest or member, by role; household and member routes need an account | None | None beyond the id |
| `GET, POST /invites/{token}`, `/accept` | Link, 192 bits, hashed, 7 days; accept needs the invited email signed in | None | A forwarded invite is useless to anyone else |
| Info kit: `GET, PUT /families/{id}/kit`, shares (4 routes) | Owner, or a co-parent the owner allowed; account required | None | None |
| `GET, POST, DELETE /families/{id}/plan-share` | Owner and co-parents; account required | None | None. One live link per family: a new one ends the old |
| `GET /plans/{token}` | Link, 192 bits, hashed, 90 days, can be turned off, opens counted | None | Guessing is infeasible. A forwarded link shows camps and weeks to whoever holds it, so it carries no names unless the parent adds them, and never ages, notes, the town or weeks away |
| `GET /shares/{token}` | Link, 192 bits, hashed, expires, revocable, every open logged | None | Guessing is infeasible |

### Registration, booking, alerts, inquiries

| Route | Auth | Limit | Abuse case |
| --- | --- | --- | --- |
| Registrations, checklist (5 routes under `/families/{id}/`) | Guest or member | None | None beyond the id |
| Package preview and share, reminder settings, booking quote and confirm (7 routes) | Owner, signed in | None | None |
| `GET /camps/{id}/distance?town=` | None | Town name only, 80 characters | Public data. The page sends a town, never a position |
| `GET /camps/{id}/map` (the site, not the API) | None | Cached 30 days | Fetches one image from the US Geological Survey for a point in the listing, never one from the request, so it can't be used to reach anything else |
| `GET /camps/{id}/registration`, `GET /registration/upcoming`, `GET /booking/status` | None | None | Public data |
| `POST /camps/{id}/registration/alerts` | None | 10 unconfirmed sign-ups per address a day | Mail-bombing an address; capped |
| `GET, POST /registration-alerts/{token}`, `/confirm`, `/stop` | Link, 192 bits | None | Guessing is infeasible |
| `GET /hearts`, `PUT, DELETE /hearts/{camp_id}` | `X-Heart-Key` header, 256 bits, issued on an alert confirm; only its SHA-256 stored | 60 new hearts per key per day | A key only adds, stops and lists alerts for its own confirmed address and never shows the address in full |
| `GET /registration-findings/{token}`, `POST .../apply`, `.../reject` | Link in the re-read's email, 192 bits, 21 days; only its SHA-256 stored | None | Apply writes a verified registration date, which emails parents who saved the camp; the link goes only to `OWNER_FORWARD_TO` |
| `GET /registration/calendar`, `/registration/calendar.ics` | None | Read only, checked dates and live camps | Public by design |
| `POST /hand-raisers` | None | 10 an hour per IP | Filling the list by script; capped. The answer is the same for a new and a known address, and no email is sent |
| `GET /camps/{id}/checks` | None | None | Public: the facts a parent can check, and counts from two parents up |
| `POST /camps/{id}/checks` | None, or signed in | 10 an hour per IP; 30 reports a day per camp emailed to the person; one confirm email an hour and three a day per address | Flooding the report queue or mail-bombing an address; capped. A report changes nothing until a person acts. A typed address proves nothing: its answers wait for the emailed link |
| `GET, POST /checks/{token}`, `/confirm`, `/stop` | Link, 192 bits, hash stored; confirm works for 7 days | None | Guessing is infeasible. Opening changes nothing. After Confirm the browser keeps the token in `localStorage` and sends it in a request body, never a URL, so later answers count at once; "stop" clears it. The page is `noindex`. The emails back carry a second, lasting token that is stored in the clear and can only delete the address: it shows no answers and confirms none, so reading it from the database gains nothing a database reader doesn't already have |
| `POST /api/v1/inquiries`, `/inquiries/link/{token}/confirm` | None, or the family | 20 an hour per IP; 5 a day per family; 40 a day per camp | Flooding a camp's inbox; capped |
| `GET /inquiries/link/{token}`, `/cancel` | Link, 192 bits | None | Guessing is infeasible |
| `GET /owners/inquiries/{token}`, `/reply` | Link, 192 bits | None | Guessing is infeasible |
| `GET, POST /owners/confirm/{token}` | Link, 192 bits | None | Guessing is infeasible |
| `GET, POST /owners/review/{token}` | Link, 192 bits, 14 days, hash stored | None | Only in the copy forwarded to `OWNER_FORWARD_TO`; whoever holds it can apply an owner's update, once |

### Camp operators and analytics

| Route | Auth | Limit | Abuse case |
| --- | --- | --- | --- |
| `POST /api/v1/claims` | None; the code goes only to an address the camp published | 5 an hour per IP, 3 a day per address, 10 a day per camp | Held for a person when the address isn't the camp's |
| `GET /api/v1/claims/verify` | Code, 256 bits, hashed, once, 72 hours | None | Raises "unverified" to "claimed"; never lowers a verified listing |
| `POST /api/v1/submissions` | None | 10 an hour per IP; every field has a length cap | Fill the review queue with junk; capped |
| `POST /api/v1/events` | None | 120 per 10 minutes per IP; 4 KB a body, checked before it is parsed | Fill `analytics_events` by script; capped. A refused event costs a parent nothing (the site fires and forgets) |
| `POST /api/v1/csp-report` (via the site's `/csp-report`) | None | 600 reports an hour, 16 KB a body | Junk rows in `csp_reports`; capped, and it keeps no full URLs |

### Camp data, MCP and the Activity API

| Route | Auth | Limit | Abuse case |
| --- | --- | --- | --- |
| `POST /search`, `/compare`, `/plan`, `/summer/first-look`; `GET /camps/...`, `/sitemap/camps`, `/activities/...`, `/schools`, `/kit/fields`, `/places`, `POST /places/nearest` | None | None; `/places/nearest`: 30 per 10 minutes per IP | Scraping public data; database load. `/places/nearest` takes a position in the body (so it stays out of request logs), rounds it to about 1 km on arrival, refuses anything but two finite numbers without echoing them, and returns a town; it stores nothing. The site sends `Permissions-Policy: geolocation=(self)` |
| `/mcp`, `/chatgpt/mcp`, `/claude/mcp` | None | 600 a minute per IP (*fixed:* now the real IP) | Scraping; runaway assistant loops |
| `/api/activity/v1/*` (10 routes) | Partner key, except the schema and session `.ics` | 120 a minute per key by default | A leaked key; revoke it in `api_clients` |
| `GET /docs`, `/redoc`, `/openapi.json`, `/health` | None | None | Shows our route list; public by choice for an agent-first API |

### Admin

| Route | Auth | Limit | Abuse case |
| --- | --- | --- | --- |
| `GET /api/v1/admin/overview` (the site's `/admin`) | A signed-in account whose Supabase `app_metadata` holds `"bunkcheck_admin": true`. Anyone else gets the 404 a missing page gives | None | Reads the waitlist, camp submissions, listing claims and registration alerts, with their email addresses. Read-only. It returns no token or token hash, and nothing from a family |

Only the service key can write `app_metadata`, so no one can make themselves an admin. The API
reads the flag from Supabase on every request, not from the session token, so taking it away
works at once. To grant or remove it, see "The admin page" in [`docs/DEPLOY.md`](DEPLOY.md).

### Internal

| Route | Auth | Limit | Abuse case |
| --- | --- | --- | --- |
| `POST /internal/cron/tick`, `/internal/*/run` (4 routes) | Secret (`BOOKING_CRON_SECRET`, `REMINDER_CRON_SECRET`) | None | Off when the secret is unset |
| `POST /internal/owner-mail`, `/internal/inquiry-mail` | Secret (`OWNER_INBOUND_SECRET`, `INQUIRY_INBOUND_SECRET`) | None | Off when the secret is unset |
| `POST /internal/owners/outreach` | Secret (`OWNER_OUTREACH_SECRET`, not the cron secret), and to send, a one-time code emailed to Andrew | 20 camps a call; the 24-hour outreach cap; 5 codes an hour, 5 tries each | Emails camps. The code is good once, for the camps and wording he was shown. Anyone who can read his inbox or run commands on the server can still send. Sends only to camps named from a preview, all still ready, with email on; returns no confirmation links. Off when the secret is unset |

## What #77 and #78 fix

### Gap 1: the assistant's spend (#78)

Requests are cheap to refuse and Opus calls are not, so the limits are on money as well as
requests. Before a chat starts, and again after every model call:

| Cap | Default | Env var |
| --- | --- | --- |
| A guest family, per day | $1 | `AGENT_GUEST_DAILY_USD` |
| A signed-in family, per day | $5 | `AGENT_FAMILY_DAILY_USD` |
| All guest families from one IP, per day | $3 | `AGENT_GUEST_IP_DAILY_USD` |
| Everyone, per day | $50 (placeholder until Andrew sets it) | `AGENT_GLOBAL_DAILY_USD` |

- Cost is priced from the token counts each call returns, at list prices. When a fallback model
  served the call, the dearer price is used, so the estimate errs high.
- A chat stops after the call that crosses a cap. A final answer is still delivered whole.
- When everyone's cap is hit, chat answers 503 with "Bunkcheck's assistant has reached its limit
  for today and will be back tomorrow. Search, your plan and your calendar still work." It logs
  an error once a day.
- Days are US Eastern days.
- Family and everyone totals live in Postgres (`ai_spend_daily`, migration 0030), added to
  atomically, so they hold across deploys and replicas. The per-IP spend tally is in memory and
  backed by the everyone cap.

At $4 per million input tokens and $20 per million output, a typical message (two or three model
calls) costs a few cents, so $1 is a real trial and $5 is a heavy day of planning. Those two
numbers should move once we see real usage in `ai_spend_daily`.

### Gap 2: the caller's address (#77)

Railway's edge sets `X-Real-IP` to the address that connected to it ([Railway, "Specs &
Limits", request headers](https://docs.railway.com/networking/public-networking/specs-and-limits)).
Railway doesn't promise anything about `X-Forwarded-For`, and its first entry is whatever the
caller sent. `campfinder/client_ip.py` reads one trusted header (`CLIENT_IP_HEADER`, default
`x-real-ip`) and falls back to the socket's peer. IPv6 callers are counted by their /64, since one
home gets a whole /64. Callers with no readable address share one bucket instead of skipping the
limit.

### Gap 3: limits in memory

Decided: request-rate limits (a minute, an hour) stay in memory. A deploy resets them, which
costs little over such short windows. Spend caps went to Postgres because a day is long and money
is the thing at risk. Redis isn't worth running at our size. Revisit if Railway runs more than one
replica of the API, since each replica keeps its own windows and the effective per-minute limit
multiplies.

### Gap 4: guest families reached by id

Checked, holds. Ids come from `gen_random_uuid()` (122 random bits). They live in the browser's
local storage, not in page URLs. Page views are recorded only for a named list of pages, none
with an id or a token in its address except camp pages (`frontend/lib/page-path.js`). Ids do appear in API
paths, so they are in Railway's HTTP logs, which only we can read. Every family route goes
through `family_access` or `authorize_family`.

## Open gaps, ranked

Fixed since this doc was written: camp claims were self-verified and could send our email to any
address without limit. See "Claims" in [`docs/owner-confirmation.md`](owner-confirmation.md). And
`/submissions` and `/events` took anonymous writes with no cap, and `/events` stored any JSON at
any size; both now have a per-IP limit and a size cap (`routers/operators.py`, issue #174). And
the site ran Next.js 14.2.3, whose middleware could be skipped with an `x-middleware-subrequest`
header (on 14.2.3 that header walked `/search` on www past the gate: 200 instead of 307). Next
14.2.35, the last 14.x release, fixes that and 11 more Next.js advisories, and the lockfile
update fixes 4 more in nanoid and source-map-js: 16 of the 46 `npm audit` listed (issue #186). And
Next 14 left support with 14.2.35; the site moved to Next 15.5.29 and React 19 (issue #188), which
clears the other 26 Next.js advisories, three of them critical. What stays is gap 1. And CI
checked tests only; since issue #175 it also runs `pip-audit` (any finding fails) and `npm audit`
(critical fails, high and lower are printed), on every PR and every Monday, and Dependabot opens
weekly grouped updates for pip and npm, majors left out.

1. **Next bundles an old PostCSS.** Next 15.5 still ships PostCSS 8.4.31, which `npm audit` rates
   high (source map file reads) and moderate (`</style>` escaping). It reads only our own CSS, at
   build time, never a visitor's input. Next 16 bundles a fixed version; move when upgrading again.
2. **The script policy only reports.** The site sends the headers from #141 (no framing,
   `nosniff`, a referrer policy, stricter ones on token pages) and, since 22 November 2026, a full
   script policy as `Content-Security-Policy-Report-Only` (`frontend/csp.js`). Browsers report
   what it would block and block nothing yet. A crawl of all 30 page types on the production build,
   sign-in and search included, found no violations. Left to do: enforce it once real traffic
   agrees (see "Turning on the script policy" below). Two limits stay after that: `script-src`
   keeps `'unsafe-inline'`, because the inline scripts Next.js writes into every page change per
   page and a nonce would make every static page render per request; and the toolbar hosts are
   allowed on preview builds only.
3. **Sign-up farms.** A signed-in family gets five times a guest's allowance, so scripted sign-ups
   are worth something. The everyone cap bounds the damage. Supabase's sign-up rate limits and
   CAPTCHA are dashboard settings.
4. **`KIT_ENCRYPTION_KEY` can't be rotated.** Covered, with a proposed fix, in the legal doc's
   Part 3.
5. **No edge layer in front of the API.** Railway's edge allows about 11,000 requests a second per
   domain and filters nothing. A flood reaches our process. Cloudflare in front of the API domain
   would add a WAF and bot filtering; then set `CLIENT_IP_HEADER=cf-connecting-ip` and accept only
   Cloudflare's addresses at the origin. Worth it once traffic is real, not before launch.
6. **Link tokens in HTTP logs.** Calendar, share and invite tokens sit in URL paths, so they are
   in Railway's request logs. Low: only we read those logs, and shares expire and can be revoked.

## Spend caps

Checked 1 December 2026 from each vendor's own docs (linked). PromptBridge LLC pays for
everything below. A hard cap stops the spending and usually the service with it; an alert only
tells you. Where a vendor offers only alerts, the in-app limits are the cap.

| Vendor | What bills us | Hard cap? | Where | Recommended |
| --- | --- | --- | --- | --- |
| Anthropic | The planning chat; the owner email reader; the listing tool and its eval | **Yes.** At the limit every call gets a 400 ("reached your specified API usage limits") until the month turns or you raise it. The chat now tells parents it is paused instead of "try again" | Claude Console, Settings, Spend limits, Monthly spend limit ([docs](https://platform.claude.com/docs/en/api/rate-limits)) | $5 now (Andrew to confirm it saved). At launch, set it to the month you can afford, and put the listing tool and eval in a second workspace with its own limit so a long eval can't pause the chat |
| Railway | The API and the hourly cron | **Yes.** At the hard limit every workload goes offline: the API and the cron stop | Workspace, Usage, Set Usage Limits, Hard limit; minimum $10 ([docs](https://docs.railway.com/reference/usage-limits)) | Soft alert $10, hard limit $25. Two to three times a normal month, so a traffic spike alerts you before the site goes down |
| Supabase | Database, sign-in, storage | **Yes, on Pro, for usage items** (egress, disk, sign-ins, storage). Compute, branches, point-in-time recovery and add-ons are not covered. The Free plan never charges | Organization, Billing, Cost Control, Spend cap: on ([docs](https://supabase.com/docs/guides/platform/spend-cap)) | Keep the spend cap on. Don't add branching or a read replica without deciding their monthly cost first |
| Vercel | The website | **Only on Pro**: a budget with "Pause production deployments" serves visitors a 503 until you resume each project. Hobby has no spend management | Team, Settings, Billing, Spend Management, Add Budget ([docs](https://vercel.com/docs/spend-management)) | On Hobby now (`docs/DEPLOY.md`, 18 November 2026): nothing to set. On Pro: budget $40 with pause on, alerts at 50% and 75% |
| Resend | Every email we send | **Yes.** Free stops at 100 a day and 3,000 a month. Paid overage is off by default; if turned on, it pauses at a set percentage of the plan | Settings, Usage, Transactional pay-as-you-go ([docs](https://resend.com/docs/knowledge-base/account-quotas-and-limits)) | Leave pay-as-you-go off. A paused send fails loudly in our logs; a bill doesn't |
| Firecrawl | Research sessions only, not the app | **Yes.** With pay-as-you-go off, out of credits means HTTP 402 and no charge | Settings, Billing, Monthly pay-as-you-go limit ([docs](https://docs.firecrawl.dev/billing)) | 0 (off), unless a task needs more and Andrew agrees the amount first |
| Stripe (later) | Fees on camp payments | No cap; fees follow revenue | n/a | Nothing to cap. Turn on Radar and dispute alerts when billing starts |
| GitHub | Actions minutes for CI | Public repository: Actions are free. A private one bills over the free minutes; the budget defaults to $0 | Settings, Billing and plans, Budgets and alerts | Keep the $0 budget if the repository goes private |
| Domain registrar | bunkcheck.ai renewal | Fixed yearly price | n/a | Auto-renew on, so the domain can't lapse |

The in-app limits on the planning chat (above, "Gap 1") sit under Anthropic's cap and stop
spend per family, per address and for everyone. Two things to line up:

- **The everyone cap should trip before Anthropic's.** `AGENT_GLOBAL_DAILY_USD` defaults to $50
  a day, so with a $5 monthly limit the Console limit trips first, and the assistant stays
  paused for the rest of the month. Set `AGENT_GLOBAL_DAILY_USD` to the monthly limit divided by
  30 ($0.15 for $5).
- **Two callers sit outside the in-app caps.** The owner email reader calls Claude once per
  email from a known camp address, at most 8,000 tokens out. The listing tool runs by hand.
  Only Anthropic's limit bounds them.

## Turning on the script policy

The policy in `frontend/csp.js` is sent as `Content-Security-Policy-Report-Only`. Reports reach
`csp_reports` through `/csp-report`. Each row keeps the site's host, the first segment of the page
path, the directive and the blocked origin, never a full URL. To read them:

```sql
SELECT site, page, directive, blocked, count(*), max(created_at)
FROM csp_reports WHERE created_at > now() - interval '7 days' AND disposition = 'report'
GROUP BY 1, 2, 3, 4 ORDER BY 5 DESC;
```

Browser extensions cause noise: `blocked` reads `chrome-extension`, `moz-extension` or
`safari-web-extension`. Ignore those. Anything else on `www.bunkcheck.ai` is a real page that the
policy would break: allow it in `csp.js` or remove what loads it.

When a week of traffic shows nothing but extension noise, enforce it: in `frontend/next.config.js`,
send the policy as `Content-Security-Policy` together with `frame-ancestors 'none'`, and drop the
report-only header. Keep `report-uri` so blocks still show up here.

## What the public key can reach

Tried as an attacker on 1 December 2026: [`docs/public-key-probe.md`](public-key-probe.md).
With only the public URL and anon key, signed out or signed in, every table, view, function,
bucket and Auth admin route refuses. CI repeats the attack against a local Supabase stack on
every pull request (`tests/test_public_key.py`, job `public-key`).

It found one hole, in databases built from our migrations rather than in the live project:
PostGIS installed in `public` left `spatial_ref_sys` writable by the anon key, and one request
could break every distance query. Migration 0000 installs PostGIS in `extensions`, as the live
project already has it.

## Supabase

The security advisor (13 November 2026) reports one notice, at INFO level: 41 tables have
row-level security on and no policies. That is the design: only the backend reads tables, with
the service key, and migration 0015 also took the public roles' table privileges.
`tests/test_migrations.py` fails if a new table ships without row-level security or with grants to
`anon` or `authenticated`. The new spend functions are closed to both roles, and
`tests/test_agent_limits.py` checks it.

### CORS and Vercel previews (19 November 2026)

The API accepts browser calls from `https://frontend-<anything>-camp-finder.vercel.app`
(`CORS_ORIGIN_REGEX`), so previews can load real data. The pattern can't prove a preview is ours:
anyone can name a Vercel project so that its address matches. That is acceptable because CORS
here guards nothing secret. The API takes a bearer token, never cookies, so a look-alike site
can't act as a visitor; it can only do what any script calling the API directly can. If the API
ever starts using cookies, remove the pattern (set `CORS_ORIGIN_REGEX` to empty) first.

