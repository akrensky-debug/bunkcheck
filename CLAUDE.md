# Working on CampFinder

Read this first, every session. Updated 14 November 2026 (preview links); 15 October 2026 (how to work); 4 October (order of work); 3 October: `main` is the trunk. This replaces the
1 October rule (on `claude/product-plan`) that made `product-plan` the only line of work.

## How to work (added 15 October 2026)

**Deeper, not bigger.** Before starting anything beyond a one-line fix, answer four questions
in a few lines, then restate the task as the deeper version and do that one:

1. What would a top professional in this field do here that wasn't asked for?
2. What is the rawest material they would start from, instead of what has already been
   digested? (The camp's own calendar, not an aggregator; a parent's actual spreadsheet, not a
   blog post about spreadsheets; the failing log, not the summary.)
3. Which specific methods and tools would they use?
4. What, other than you or Andrew, would show the result is right? (A test, a source with a
   date, a real parent, a browser run, CI.)

Deeper means more rigor on the same task. It does not mean more scope.

**Share the thing, not the folder.** When you hand Andrew something to read or check, give a
link that opens it: the Google Doc or Drive file link, the artifact URL, the PR or the file on
GitHub, the preview deploy. A folder path or "it's in docs/" is a fallback, never the answer.
If something only exists locally, say so and offer to publish it.

**Every review gets a preview link (added 14 November 2026).** Each PR you hand Andrew comes
with a link he can open to see the change working, in the PR description and in your message.
- A change to the site: the Vercel preview from the PR's Vercel comment, opened at the page that
  changed. Load it first and check it shows the change; a preview of an older commit doesn't count.
- A change the site doesn't serve (the API, the MCP tools, the camp cards): Vercel has no preview
  for it, so publish the closest thing you can, such as a private page running the new code on
  real data, and say plainly that it isn't a deploy.
- Docs only: the file on GitHub, on the PR's branch.

**Always-on skill: `anthropic-skills:writing`.** Load it before writing anything a person will
read: docs, PR descriptions, commit messages, emails, UI copy, and the closing summary of a
task. It sets Andrew's voice and the house rules (no dashes in prose, plain verbs, the ask up
front).

## Name

The product is **Bunkcheck** (lowercase c, decided 13 October 2026; www.bunkcheck.ai). Everything a
parent, a camp or an assistant sees says Bunkcheck. The repository, the `campfinder` package, table names and
older docs keep the working name CampFinder; don't rename them.

## Branches

- **`main` is the trunk.** Cut one branch per change from current `main`, open a PR back to
  `main`, and keep each PR small enough to review in one sitting. Bring `main` in with a merge;
  never force-push someone else's branch.
- One session writes code in an area at a time. Before starting, read the open PRs and the
  recent `git log origin/main`. If another session owns the area, ask Andrew.
- `claude/product-plan` is **retired and read-only**: a source to port from, not a base. Its
  migrations runner, listing tool, product docs and the allergy fix are already on `main`.
  Owner confirmation and the listing change log are on `main`; registration alerts are built
  fresh on `main`'s booking tables, family data export on `main`'s own tables. Nothing left
  to port.
  Its `families`/`children`/`child_medical` schema is **not** coming over: `main` keeps its own
  family model (`families.profile`, the encrypted info kit, household members).
- Retired, merged or superseded: `claude/beautiful-hawking-yxgc0q`,
  `claude/ingest-eval-product-plan-txy5x3`, `claude/magical-fermat-add6y2`,
  `claude/assistant-apps`.

## What to read

`README.md` (setup, endpoints), `docs/PRODUCT.md` (mission, trust rules), `docs/ROADMAP.md`
(order of work), `docs/decisions/company.md` and `docs/decisions/agents.md` (settled rules),
`docs/DEPLOY.md`, `docs/household.md`, `docs/activity-api.md`, `docs/chatgpt-app.md`,
`docs/claude-connector.md`, `docs/ingest-test-set.md`, `docs/owner-confirmation.md`,
`docs/booking-strategy.md`, `docs/registration-alerts.md`, `docs/inquiries.md`,
`docs/parent-checks.md` (parents confirm or report a fact; steps 1 to 3 of 4 built: the camp page line, `/checks/[token]`, counts, and the email back),
`docs/security.md` (threat model, every public route with its auth and limits, open gaps).

## Order of work

Done: household sharing, real camp data, year-round activities, owner confirmation with the
listing change log, registration day, registration alerts, camp logic moved into services, Phase 1 removals
(Pro plan, email gate, lead capture), listing fields (slug, spots), family data export, one
shared test fake, `leads` and the Pro columns dropped (migration 0013). Since then: listing
updates by email (#88; off unless `OWNER_UPDATES_FROM_MAIL=1`, and a person applies each one),
inquiries, the registration calendar and hearts (#190 to #194), parent checks step 1 (#135),
owner email batches through the API (#210), Google sign-in (#201; the button shows once Google
is on in Supabase), the admin page (#178), and Next.js 15.5 (#206).

The backlog is GitHub issues labelled `ready`; Andrew applies the label. Updated 4 December 2026:

1. Emails: one shared layout, then the wording, then the Supabase sign-in emails (#196 to #199).
2. ROADMAP Phase 3, request a spot: plan first, on top of the inquiry flow (`docs/inquiries.md`).
   Sending a child's details to a camp waits on counsel (trust rule 2).
3. Sign in with Apple (#202, #203) and calendar subscriptions (#204).
4. The legal workstream (#205) is Andrew's to lead; sessions keep the policy and terms true to
   the product and note each change in `docs/legal/README.md`.

## Where code goes

- Camp search, detail, compare and plan live in `campfinder/services/` (`search.run_search`,
  `camps.get_camp_detail`, `compare.compare_camps`, `plan.build_summer_plan`), with request and
  response models in `campfinder/models/`. Routers only call them. Services raise
  `services.errors.NotFound`, which the API turns into a 404 and the tools into a message.
- Only `campfinder/routers/` and `main.py` may import a router; `tests/test_camp_services.py`
  fails otherwise.

## UI

- Pages are built from `frontend/components/ui` (Button, Heading, Text, Section, List, Field,
  SearchBar, Composer, TrustMark…). Tokens live in `tailwind.config.ts` and `app/globals.css`;
  use role names (`text-ink`, `bg-surface`, `border-line`), never raw colors or arbitrary values.
- `npm run check:ui` (also in CI) fails on hex colors, arbitrary values, emoji and uppercase
  labels outside `components/ui`. Every primitive renders at `/ui`; rules in
  `components/ui/README.md`. `/kit` is the family info kit, not the UI kit.
- Design work starts with the `bunkcheckdesign` skill: one meaning per color, and the kit beats a
  general design guide.
- Repo skills in `.claude/skills`: `apple-design`; `improve-ui`, a read-only audit of one page
  against the kit's own rules; `fixing-metadata`, for titles, descriptions and share previews
  on a new page. The last two are pinned copies from `ui-skills` 0.2.4, with our notes on top.

## Schema

- Change the database only with a new `migrations/NNNN_*.sql`; never edit an applied one and
  never add a `schema_*.sql`. `python -m campfinder.migrate` applies pending files and Railway
  runs it before every deploy. Keep migrations idempotent (`IF NOT EXISTS`), because some were
  also applied to the live project by hand.
- Every new table gets row-level security on. Only the backend (service key) reads tables.
- By hand on Supabase, use the MCP `apply_migration` with single-quoted function bodies
  (`$$` bodies time out).

## Trust rules in code

- The info kit is encrypted and never sent to the AI model. Only the owner, or a co-parent the
  owner grants, opens it. Medical and allergy details belong there, not in `families.profile`.
- No family or household data on the MCP server or the Activity API; family tools are
  in-app only.
- Anything the assistant would send to another person (assignments, invites, messages) is
  proposed as a card. The parent confirms it.
- A new table holding family data must be added to `services/family_export.py`, so the
  owner's download stays complete; strip columns that work as keys (`SECRETS`).

## Running it

- Tests: `python -m pytest` (not bare `pytest`). Database tests start a throwaway Postgres
  16 with PostGIS (`postgresql-16`, `postgresql-16-postgis-3`), or use `TEST_DATABASE_URL`.
  Household, agent, booking and reminder tests use the one set of in-memory fakes in
  `tests/fakes.py`; give a new table its defaults there.
- Frontend: `cd frontend && npx tsc --noEmit && npm run check:ui && npm run build`.
- CI (`.github/workflows/test.yml`) runs both on every PR.
- The listing tool eval: `scripts/run_ingest_eval.sh` (reads `CAMPFINDER_ANTHROPIC_API_KEY`).
  Check the key is set without printing it. The fetcher takes a refusal (401, 403, 429) as the
  answer: ask the owner for the brochure, never work around a camp's bot filter.

## Firecrawl only when it adds something (added 13 November 2026)

Firecrawl costs credits, and the daily allowance runs out mid-task. The free tools come first:

- **A camp's page or PDF:** the repo fetcher, `campfinder/ingest/fetch.py`. It says it's a bot,
  takes a refusal as final, reads PDFs, and falls back to a browser for pages built by script.
- **Web search:** the built-in web search.

Use Firecrawl only for what those can't do: an Alexandria data source (Google Trends by metro
was the first), a page the repo fetcher can't render, a PDF over its 8 MB cap. Say what it's
for and roughly what it costs before you start. Never use its stealth proxy or any other way
past a site's bot filter.

## Never without Andrew

Merging to `main`, deploying, anything destructive on Supabase or Railway, sending email to a
camp or a parent, and starting new sessions that write code.
