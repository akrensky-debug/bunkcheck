# Camp page: this summer's facts lead; last season's price and weeks are set apart as reference

Written against: 8f4cbc4 (origin/main, 30 December 2026)

## Evidence chain

- Surface: `/camps/[id]` for a camp with `last_season` true, for example
  `/camps/aim-high-academy-summer-day-camps-east-greenwich` (2026 price, 9 sessions from 2026)
- Problem, seen on the live page at 390px:
  1. The bold facts line under the name reads "Ages 3–10 · $375 a week (2026) · Extended care": last
     season's price has the same weight as facts that hold this year.
  2. "2026 sessions" shows all nine 2026 weeks in full ink, one row each, before Registration. On a
     phone they fill most of the first two screens, so the page leads with last summer's schedule,
     and "2027 date not posted yet" comes only after it.
- Design evidence: Andrew's decision, 30 December 2026: last year's dates, times and costs are a
  placeholder, not guaranteed, and each page needs a clear visual hierarchy.
- Owner: `frontend/app/camps/[id]/CampPage.tsx` (facts line under the heading; the Sessions section)
- Scope and affected surfaces: camp pages where `camp.last_season` is true; current-season pages unchanged
- Uncertainty: `claude/color-system` (open since 29 December) also edits `CampPage.tsx`

## Design decision

For a camp still on last season's details: (1) the bold facts line keeps only facts that hold this
year (ages, extended care, setting) and drops the price; last season's price appears right under it
in muted `text-small`: "$375 a week in 2026, for reference. 2027 price not posted yet." (2) The
Sessions section is titled "Last summer's weeks", opens with the season note, and keeps the week
rows inside a closed `<details>` whose summary reads "See the 9 weeks from 2026 (for reference)";
the rows inside use muted text. Current-season camps keep today's layout.

## Reuse

- `text-muted`, `text-small`, `Notice` (season note already rendered there), `Meta`
- Exemplar: the "Not posted yet" `<details>` list in `frontend/app/registration-dates/page.tsx`

## Changes

1. `frontend/app/camps/[id]/CampPage.tsx`, facts line under the `Heading`
   - Change: when `camp.last_season`, leave the price out of the bold line and render a muted
     `text-small` line under it with the wording above.
   - Preserve: the line's order and content for current-season camps.
   - Verify: the 2026 price is never in semibold ink.
2. Same file, Sessions `Section`
   - Change: when `camp.last_season`, title "Last summer's weeks", keep the `Notice`, wrap the `<ul>`
     of sessions in `<details>` with the summary above; row titles `text-muted` instead of `text-ink`.
   - Preserve: `SessionsFitLine` and `CampCalendar` for signed-in families; current-season layout.
   - Verify: at 390px, Registration is reachable within about one screen of the About section.

## Scope

- Inherit: every last-season camp page
- Verify: a 2027 camp page (for example Esh Circus Arts after PR 270) looks unchanged
- Exclude: Quick facts' "Price $375 a week in 2026" row (already labeled), the summer board

## Validation

- Product: a parent can tell within the first screen what's confirmed for 2027 and what's last year's.
- Interface: the example camp at 390px and 1280px, light and dark; a 2027 camp for comparison.
- System: no new primitive.
- Repository: `cd frontend && npx tsc --noEmit && npm run check:ui && npm run build` → all pass

## Stop conditions

- Stop if `claude/color-system` hasn't merged: build on top of it, or ask Andrew first.

## Design documentation

- After acceptance: record in `frontend/components/ui/README.md`: "Last season's dates and prices are
  reference only: muted, labeled with their year, never in a headline or bold facts line."
