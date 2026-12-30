# Search results: last season's price reads as a placeholder, not the card's headline

Written against: 8f4cbc4 (origin/main, 30 December 2026)

## Evidence chain

- Surface: `/search` (for example `/search?location=Providence%2C%20RI&age=8`), each result card
- Problem: on the live page at 390px and 1280px, nearly every card's largest, boldest element is a
  2026 price ("$550/wk"), with only a small grey "2026 price" caption under it. A parent scanning
  the list reads last summer's price as this summer's.
- Design evidence: Andrew's decision, 30 December 2026: "last year's dates, times and costs are
  clearly a placeholder, work in progress, not to be guaranteed", and "clear visual hierarchy on
  each page". `Price` (`frontend/components/ui/Meta.tsx`) draws the amount in `font-display
  text-h3 text-ink`, the card's strongest type.
- Owner: `frontend/components/CampCard.tsx`, the price slot (`camp.price_per_week` branch)
- Scope and affected surfaces: every `CampCard` with `camp.last_season === true`
- Uncertainty: none for the source; the visual result needs a preview check

## Design decision

When `camp.last_season` is true, the price slot shows last season's price in the muted secondary
style, not the bold `Price`: "$550/wk in 2026" on one line and "may change" under it, both
`text-small`/`text-caption` and `text-muted`. Current-season prices keep the bold `Price`. The
card's headline becomes the camp name, as the hierarchy intends.

## Reuse

- `text-muted`, `text-small`, `text-caption` (tokens in `frontend/tailwind.config.ts`)
- Exemplar: the existing `price_label` branch in `CampCard.tsx` (muted `text-small` in the same slot)

## Changes

1. `frontend/components/CampCard.tsx`
   - Change: split the `camp.price_per_week` branch. Current season: unchanged `<Price ... />`.
     Last season: `<span className="flex shrink-0 flex-col items-end text-right"><span
     className="whitespace-nowrap text-small text-muted">${amount}/wk in {season_year}</span><span
     className="text-caption text-muted">may change</span></span>`.
   - Preserve: tabular alignment, the slot's position, the `price_label` branch, analytics click.
   - Verify: on a 2026-priced camp the amount is muted and no larger than the meta line.

## Scope

- Inherit: `/search` result cards; any other page rendering `CampCard`
- Verify: `rg "CampCard" frontend` and check each consumer still reads correctly
- Exclude: the Claude and ChatGPT card widget (`campfinder/chatgpt/widget.html`), a separate surface

## Validation

- Product: a parent scanning Providence results can tell 2027 prices from last year's at a glance.
- Interface: `/search?location=Providence%2C%20RI&age=8` at 390px and 1280px, light and dark;
  one card with a 2027 price and one with a 2026 price side by side.
- System: no new primitive; `Price` unchanged.
- Repository: `cd frontend && npx tsc --noEmit && npm run check:ui && npm run build` → all pass

## Stop conditions

- Stop if `claude/color-system` has merged and changed `Price` or the muted tokens: re-read first.

## Design documentation

- After acceptance: add to `frontend/components/ui/README.md` under `Price`: "Last season's price is
  never drawn with `Price`; show it muted with its year and 'may change'."
