---
name: bunkcheckdesign
description: Bunkcheck's design rules, covering color meanings, type, layout, components, motion, a nice and helpful voice, and the checks that enforce them. Use before designing, building, restyling or reviewing anything a parent or camp sees under the Bunkcheck name, such as a page, screen, component, email, mockup, artifact, chart, social image or slide. Also use when asked about the UX toolkit, UI kit, brand colors or palette. Not for PromptBridge or other brands.
---

# Bunkcheck design

Bunkcheck is a summer camp planner for busy parents. Most are on a phone, short on time, and
doing this in winter. A screen is good when she knows in five seconds what needs her and what to
press.

## Where the rules live

In the repository (`akrensky-debug/bunkcheck`), the code is the source and wins over this file:

- `frontend/components/ui/README.md`: every rule, token and component. Read it before any UI work.
- `frontend/app/globals.css` and `frontend/tailwind.config.ts`: the tokens.
- `/ui` on the site: every component, rendered.

Outside the repository (a mockup, an artifact, a deck), use the values below.

When a general design guide disagrees with this one, this one wins. That includes
`frontend-design`, which pushes for a new look each time. Use it for craft and self-critique, not
for a new palette or typeface. Andrew's words in the conversation beat both.

## Color: one meaning each

| Color | Its one meaning | Values |
| --- | --- | --- |
| **Navy** | What you read and what you press | `#14213D`; quiet text `#565E70` |
| **Yellow** | This needs you: an open week, a registration day ahead | `#F5D96B`, always with navy on it |
| **Green** | Done, confirmed, open to her | `#0E7556` on `#D3EBE1` |
| **Amber** | In progress, at risk, or a warning | `#964D09` on `#FBE4C4` |
| **Red** | Closed, full, failed, delete | `#8A1C12` on `#F8DAD5` |
| **Plum and violet** | Which kid, beside the name | `#14213D` `#B85C8B` `#423FAD` `#663A60` `#8877EC` |
| **Paper, white, tint** | The page, inputs, a quiet wash | `#F7F5F0`, `#FFFFFF`, `#EFECE4` |

1. An open week is yellow everywhere, never red. Nothing has gone wrong; there is a week to fill.
2. Yellow is never text, never an empty shape and never decoration. No yellow icons, checks,
   borders or warnings. The logo and the home headline's marker are the only brand uses.
3. Color is never the only signal. A status has its own shape and a word. A kid's color sits
   beside the kid's name.
4. Need a new color? You probably need a word or a shape. If not, give it a meaning no other color
   has, and add it to the kit's table and to `APART` in `frontend/scripts/check-contrast.mjs`.

## Type

Figtree, 700 to 800, for headlines. Atkinson Hyperlegible Next for everything else, chosen because
it is easy to read. Two families, no third. Numbers in a column line up (`tabular-nums`).

## Layout and components

- Phone first, at 390 px. The main action is on the first screen.
- One primary button per view, a navy pill. It says what happens: "Save my spot", not "Submit".
- Whitespace and hairlines before boxes. A container has to earn its place.
- Build from `components/ui`. If something is missing, add it there, not on the page.
- Change a band's background only when the page's job changes.

## Our signature: the calendar

Bunkcheck is remembered for real camp dates and weeks laid out as a calendar, with the days and
weeks that need her in yellow. Reach for that before stock photos, illustrations or a big number.
Show only dates checked against the camp's own site. Label made-up examples as examples.

## Emails

Build every email with `campfinder/emails/layout.py`. To a parent: a calendar day (yellow ahead,
green once it's open), the news as a headline, the camp, then one button. No "Hi,", no sign-off, no
box inside the card, and nothing said twice. Letters from Andrew to camps stay plain letters.

## Motion

Press feedback and short color changes. The headline marker draws once and the open weeks lift
once. Nothing else moves by itself, and nothing moves for people who ask for reduced motion.

## Nice and helpful

Bunkcheck is nice and helpful, everywhere: every screen, email and error. It sounds like a friend
who has done this before and has a minute for you.

- **Nice:** be on her side. Never blame her, rush her or make her feel behind. An open week is a
  week to fill, not a failure. No guilt, no countdown pressure, no "Are you sure you want to miss
  out?"
- **Helpful:** every message leaves her with a next step she can take. A dead end offers the
  nearest useful thing: another town, a reminder, the camp's own page.
- **Show it, don't announce it.** Kindness is saving her a step, remembering her answer and
  telling the truth about a date. It isn't exclamation points, "Oops!" or cheerleading.

| Instead of | Write |
| --- | --- |
| Invalid email address. | That email looks like it's missing something. Check it and try again. |
| No results found. | No camps for that week near Barrington. Try a wider area, or see the week after. |
| You have 3 unplanned weeks! | Three weeks left to fill. Want to start with July 12? |
| Registration date unavailable. | This camp hasn't posted its 2027 date yet. Tap the heart and we'll email you when it does. |

## Words

Short sentences, plain verbs, sentence case. No emoji, no all-caps labels, no dashes in prose.
Say what is known and what isn't: "2027 date not posted yet". An error says what happened and what
to do next.

For anything longer than a label, load Andrew's `writing` skill if it is available.

Andrew's rules for copy, from his reviews in December 2026:

1. **Write American English**, the way a parent in Rhode Island talks. That covers spelling
   (canceled, miles) and phrasing. Never "says so", "have on", "happy to drive" or "already sorted".
2. **Use the word people already know.** Connect, publish, unsubscribe. Don't invent a softer phrase
   for a button everyone has seen before.
3. **Say it once.** If the heading, the button or the next section already says it, cut the line.
4. **Don't overblow it.** Say what the thing does and stop. No scene setting, no promises.
5. **No totals before there is something to add up.** Weeks covered and money spent appear after she
   picks camps, never on the first screen.
6. **Name a page for what she does there.** "Plan your summer", not "Your summer".

| Instead of | Write |
| --- | --- |
| See it in your calendar | Connect your calendar |
| A camp you haven't booked yet says so. | Camps you haven't booked are marked "not booked." |
| How far are you happy to drive? | How far will you drive? |
| A few quick questions and your summer takes shape below. | Answer what you can and skip the rest. |
| Who has what, and what nobody has yet | Email me the week ahead on Sundays, with any jobs that still need someone |
| One click stops it. | Unsubscribe any time. |

When Andrew corrects a line, fix it everywhere it appears, and add the rule here in the same pull
request if it isn't covered yet.

## Never

- Drawings or photos that suggest a real camp or child we don't have.
- Medical or allergy details on a shared or public screen.
- A claim, count or review we can't point to.

## Before you call it done

1. In the repository: `cd frontend && npx tsc --noEmit && npm run check:ui && npm run build`.
   `check:ui` fails raw colors, yellow outside the kit, low contrast and colors that blend for
   color-blind parents. Fix the design. Don't loosen a check to pass it.
2. Look at it at 390 px and at desktop width, and once in simulated red-green color blindness
   (Chromium: `Emulation.setEmulatedVisionDeficiency`, `deuteranopia`).
3. Ask of every yellow thing: what does she need to do about this? No answer, no yellow.
4. Read every message as a tired parent at 10 p.m. Is it kind, and does it say what to do next?
   Then read it against the six rules in Words.
5. Give Andrew a link that opens the change (`CLAUDE.md`, "Every review gets a preview link").

## Changing these rules

Andrew decides. Change the kit's README and tokens first, then this file in the same pull request.
