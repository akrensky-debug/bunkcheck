# Chicago sweep: how the candidate list is made

Started 31 December 2026 at Andrew's request ("start on adding Chicago and suburbs"). This step only
finds camps. Drafts come next, from each camp's own pages, and Andrew approves before anything is live.

Three areas: `city.json` (Chicago), `north.json` (North Shore and northwest suburbs), `west-south.json`
(western and southern suburbs, Illinois only). Each file is a list of entries:

    {"name", "operator", "town", "state": "IL", "url", "kind", "found_via", "refused", "note"}

- `url` is the camp's own page (or the park district's, museum's or school's), never a directory.
- `kind`: day, sleepaway, sports, arts, theatre, stem, nature, academic, special needs or town.
- `refused`: true when the camp's site refused our reader (401, 403, 429 or a bot check). That is
  final: no other route to the page. Record it and move on.
- `note`: the season the page shows (2027, 2026, older or none), who can enroll if limited, and
  anything the drafter needs. Leave out staff names.
- Camps must be open to the general public. Leave out members-only and troops-only camps. Keep camps
  limited to a town's residents, and say so in the note.
- One organization with several sites: one entry per site only if each has its own page, dates or price.
