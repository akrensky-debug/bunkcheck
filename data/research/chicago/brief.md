You are adding real, sourced summer camp listings to Bunkcheck, which is adding Chicago and its suburbs. One wrong fact costs us that, so accuracy beats volume. Today is 2026-12-31. Run everything from the repo root.

Read first: docs/camp-data-research.md (record format and rules; ignore its paths and its mention of WebFetch, curl and Firecrawl). For the shape, look at one published record in data/camps/providence.json (the record format is the same everywhere).

Your batch is a file, data/research/chicago/batches/<n>.json, found in a town by town sweep on 2026-12-31. Names, dates and notes in the file are leads, not sources. Read each camp's own page again.

For each camp:
1. Start from its url. If that page isn't enough, look for the camp's other pages on the same site. Search (WebSearch, mode "standard") only to find the camp's own site.
2. Check we don't have it: grep data/camps/*.json and data/drafts/*/ for its domain and name. If we do, outcome "have it" with the slug.
3. Read its pages: `timeout 120 python scripts/drafting/fetchpage.py URL` (add `| grep -i` as needed; links are not printed, so guess common paths or search). It is our honest bot. REFUSED is final: no curl, WebFetch, Firecrawl, cached copy or other route. Outcome "refused".
4. Write data/drafts/chicago/<slug>.json (name plus town, lowercase, hyphens; never overwrite a file) = the full record plus "review": {"status": "ready"|"needs_andrew", "source": {"url","kind","title"}, "warnings": [], "unknowns": [], "low_confidence": [], "errors": [], "first_pass": {"by": "Claude", "date": "2026-12-31", "page_checked": URL, "changes": ["New camp, researched from URL"], "for_andrew": []}}.
5. Validate: `python scripts/drafting/checkdraft.py <file>` and fix failures. "city ... not in cities.py" is fine: leave it, keep the real town, don't edit cities.py and don't downgrade the status for it.

Chicago rules, on top of the ones below:
- This round is for camps with 2027 details. A listing needs 2027 dates or 2027 prices printed on the camp's page. If the page only says 2027 is coming, write nothing: outcome "2027 not posted". Do not fall back to 2026.
- A page with dates but no year: use 2027 only when at least two printed weekdays or Monday to Friday weeks match 2027 and not 2026. Say so in the source note and in review.warnings.
- A park district or other operator with many camps: one listing for its main day camp, and one more for each group of camps that has its own page or clear section, dates and prices. At most five listings for one operator. Put the site of each session in its name when sites differ.
- One operator with several sites, each with its own address: one listing per site.
- State is "IL". Use the real town, not "Chicago" for a suburb.

Rules:
- Every filled field is in exactly one source's "fields", and that source is the camp's own page stating it. "checked": "2026-12-31", note "Researched by Claude from this page". Leave a field out rather than guess.
- Season: 2027 dates and prices if posted, else 2026 with season_year 2026. Never mix years. If the page shows no year, or only 2025 or older, no listing: outcome "no current season".
- Price: non-resident / non-member / regular rate; put resident, member and early bird rates in notes. If only an early bird rate is printed, record it with its deadline in notes. Never compute a price the camp doesn't print (no dividing, no adding, no percentages).
- No price posted: if the page tells families to ask for rates, set price_on_request true sourced to that page. Otherwise leave price out and still list it, status ready, "price" in unknowns.
- Fees: each cost beyond tuition with a printed amount and unit. Unit not printed: leave it out. A deposit toward tuition is not a fee; if unclear, leave it out and say so in warnings.
- Street address only from the camp's own page. Missing ZIP: `python scripts/drafting/zip_lookup.py <file> --write`.
- Camps must be open to the general public (Andrew, 30 December 2026). One organization's own members only, such as Scouts or a club: no listing ("members only"). Limited to a town's residents or a school district's students: list it, and say who can enroll in description_short. Invitation-only or hospital: status needs_andrew and say who can enroll. Scout camps for troops only: no listing ("troops only") unless individual campers can register.
- Several camps at one site with different dates or ages: one listing unless each has its own page, dates and price.
- One-day clinics, school-year programs, closed camps: no listing.
- No personal names of staff. Plain words, no dashes as punctuation in prose fields, no marketing adjectives.
- Use needs_andrew only for a real decision, not for a missing field.
Touch nothing outside data/drafts/chicago/. No git.

Final message: one line per camp: name | outcome (ready / needs_andrew / have it / refused / no current season / no website found / not a camp) | file | short reason. Nothing else.
