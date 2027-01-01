# Bunkcheck UI kit

Pages and feature components are built from these primitives and the design tokens. See them
all rendered at `/ui` (not linked from the site, `noindex`).

## Rules

- **No raw values outside `components/ui`.** No hex colors, no arbitrary Tailwind values
  (`text-[#…]`, `rounded-[22px]`, `max-w-[85%]`), no default palette (`gray-500`, `red-600`),
  no default type sizes (`text-sm`). If something is missing, add a token or a variant here.
- **No emoji, no symbol glyphs** (✓ → ↗ ›) in the UI. Use `<Icon>` or words.
- **Sentence case everywhere.** No uppercase, tracked eyebrow labels.
- **Whitespace and hairlines before boxes.** Separate sections with `Section divided` or a
  `border-line` rule. Use `Surface` only when a container is truly needed.
- **One color, one meaning.** See Color, below. check:ui fails yellow outside the kit, a bare
  status color, and a kid color on text.
- **Motion:** color and background transitions (150 ms), the page fade, and press feedback.
  Nothing lifts, slides or staggers, with two exceptions that each tell part of the story and
  play once: the home headline's highlighter draws across, and the waitlist page's example summer weeks fill
  in left to right when it scrolls into view, open weeks last. `prefers-reduced-motion` turns
  it all off (globals.css).
- **Press feedback:** a control answers on press, not on release. Buttons, round buttons, chips
  and tiles carry `press` and shrink to 97% while held; rows tint and text links dim. Under
  reduced motion only the color change stays. From the `apple-design` skill.
- **The header** is a translucent material whose hairline fades in once content scrolls under
  it (`.chrome`). Reduced transparency and increased contrast make it solid; increased contrast
  also strengthens every hairline.
- **Full height is `dvh`.** `min-h-dvh` or `h-dvh`, never `h-screen` or `100vh`, which run under
  a phone's browser bar and hide the bottom of the page. check:ui flags both.
- **Never block paste.** Parents paste policy numbers, phone numbers and sign-in codes.
  check:ui flags `onPaste`; a handler that only reads what was pasted carries a
  `ui-check-ignore` comment saying so.
- **Ask before anything a parent can't take back.** Deleting, leaving a family, removing a
  person, resetting a link: the question says what is lost, then the action runs. A removal
  that one tap puts back doesn't need the question.
- **Numbers in a column take `tabular-nums`**, so prices, dates and counts line up row to row.
- `npm run check:ui` enforces the mechanical parts in CI. A line that must break a rule (for
  example a literal color in Next metadata) ends with a `ui-check-ignore` comment saying why.

## Color

A parent should be able to learn each color once. Four jobs, and nothing else gets a color:

| Color | Its one meaning | Where |
| --- | --- | --- |
| **Navy** | What you read and what you press | text, icons, primary buttons, focus |
| **Yellow** | This needs you | an open week, a registration day ahead (`Flag`, `NEEDS_FILL`, `needs`) |
| **Green, amber, red** | How it stands | `go` done or open to her; `caution` in progress or at risk; `stop` closed, full or failed |
| **Plum and violet** | Which kid | a dot or an edge beside the kid's name on the family week |

- **An open week is yellow everywhere:** the home page example, the summer board, a camp page, the
  assistant. It isn't red. Nothing has gone wrong; there is a week to fill.
- **Red means nothing to do here,** or that something failed or will be deleted. A saved heart is
  filled ink, not red.
- **Yellow never carries text and never stands empty.** On paper it is 1.3:1, so it always holds
  an ink word, number or shape. No yellow icons, checks, borders or warnings. The logo and the
  home headline's marker are the only brand uses.
- **Color is never the only signal.** Every status has its own shape and a word. Every entry on
  the family week says the kid's name when there is more than one kid.
- **Colors that mean different things stay apart for color-blind parents.** `check:contrast`
  measures every pair in normal vision and in the three kinds of color blindness, at 8 or more
  (12 between kids) in OKLab x 100. Change a token and it tells you what it now collides with.
- **Need a new color?** You probably need a word or a shape. If not, it needs a meaning no other
  color has, a row in this table and a line in `APART` in `scripts/check-contrast.mjs`.

## Tokens

Defined once as CSS variables in `app/globals.css` (`:root`), mapped to role names in
`tailwind.config.ts`. A dark theme redefines the variables; nothing else changes. When it
comes, show depth with lighter surfaces, not shadows, which barely read on a dark page.

| Role | Use |
| --- | --- |
| `bg` | page background (paper) |
| `surface` | inputs, menus, the rare container (white) |
| `ink` | text and icons (night navy) |
| `muted` | secondary text, AA on `bg` and `surface` |
| `line` | hairlines and borders. Translucent (`--line-alpha`), so it shows on any fill |
| `tint` | hover wash on rows and ghost buttons, info notices |
| `accent`, `accent-hover`, `accent-ink` | primary buttons and the user's chat bubble; text on them |
| `highlight` | flashlight yellow: this needs you. Kit only (#F5D96B) |
| `go`, `go-soft` | done, confirmed, has a place (#0E7556 on #D3EBE1) |
| `caution`, `caution-soft` | in progress or at risk; warn notices (#964D09 on #FBE4C4) |
| `stop`, `stop-soft` | closed, full, failed (#8A1C12 on #F8DAD5) |
| `checked`, `checked-soft` | trust: verified. An alias of `go` |
| `error`, `error-soft` | errors, remove, delete. An alias of `stop` |
| `focus` | focus outline |
| `series-1…5` | one color per kid on the family week: marks only, beside the name |

Type: `text-display` (home hero only), `text-h1` (page title), `text-h2` (section),
`text-h3` (row and card titles), `text-lead`, `text-body`, `text-small`, `text-caption`.
Radius: `rounded-sm` 8, `rounded-md` 12, `rounded-lg` 16, `rounded-pill`. A rounded thing
inside another one gets the outer radius minus the padding between them, so the corners
stay concentric (`Composer` is the worked example). Shadow:
`shadow-soft`, only for floating things (composer, search bar, menus, and the example summer,
which sits on the page like a screen from the app). Widths:
`max-w-narrow` 720, `max-w-default` 1024, `max-w-wide` 1152, `max-w-measure` 65ch.
Spacing follows Tailwind's 4px scale; stick to 1, 2, 3, 4, 6, 8, 12, 16 (and 24 for page
top space).

## Primitives

| Component | For |
| --- | --- |
| `Button` | Every button. `primary` (one per view), `secondary`, `ghost`, `link` (inline action), `quiet` (cancel, housekeeping), `danger` (remove, delete). Sizes `sm`/`md`/`lg`. `href` renders a link; `external` opens a new tab. `icon`/`leadingIcon` add an Icon. |
| `IconButton` | A round button with one icon. `label` is required. |
| `Icon` | Inline SVG line icons: arrow-right, arrow-left, arrow-up, check, search, x, chevron-*, calendar, user, plus, external, bell, lock, users, board, chat, clock, share, copy, facebook, pin, and the five status shapes (status-needs, status-go, status-caution, status-stop, status-neutral). Stroke is 1.5px to match body text; `Button` raises it to match its semibold label. |
| `Heading` | `display`, `h1`, `h2`, `h3`; `as` overrides the element. |
| `Text` | `lead`, `body`, `small`, `caption`; tones `ink`, `muted`, `error` (`checked` remains for trust; a status uses `StatusMark`). Capped at 65ch unless `wide`. |
| `Container` | Page width (`narrow`, `default`, `wide`) and gutters. |
| `Stack` | Flex column or row with a gap from the rhythm. |
| `Section` | Heading, optional description and action, content. `divided` adds the top hairline. |
| `Divider`, `Surface` | A hairline; a white container. |
| `Band` | A full-width background behind one section of a long page. `tint` shows the product, `ink` holds the promises; paper is everything else. Change the background only when the page's job changes, and never put two bands of the same tone side by side. |
| `Input`, `Textarea`, `Select` | Form controls (`fieldSize` `sm`/`md`). |
| `Field` | Label, control, hint, error. Children can be a function of the generated id. |
| `Checkbox`, `ChoiceChip` | A single yes/no; pick several (or one, `type="radio"`) from a short list. |
| `SearchBar`, `SearchField` | The unified pill search bar. |
| `Composer` | The chat input (`hero` or `dock`). |
| `ActionTile` | A large button for one thing a person can do: icon on a tint square, a verb-first title, an optional hint. `href` makes it a link, `onClick` a button. With `children`, `expanded` and `onToggle` it is a preview: the tile opens in place to show a short explanation and the button that goes on, so nobody lands on a new page before knowing what it is. Keep one preview open at a time. Use a grid of tiles where a page would otherwise describe its features. Hover darkens the border; disabled fades to 40%. |
| `List`, `ListRow` | Hairline-separated rows. `href` makes the whole row a link with a hover wash. |
| `Meta` | A muted line of facts joined with " · ", skipping empty parts. |
| `Price` | Bold amount plus muted unit ("$385/wk"). |
| `TrustMark` | A listing's verification status (`TRUST` holds the labels). `components/TrustBadge` wraps it and adds "ACA accredited". |
| `StatusMark` | A status as shape plus word: `tone` needs, go, caution, stop or neutral; `size` sm (caption) or md (small); `weight="regular"` for a sentence. |
| `StatusDot` | The shape alone, for dense places: go a filled circle with a check, caution a half-filled circle, stop a square with an x, needs a yellow circle, neutral a dash. Sizes sm 12, md 14, lg 20. Pass `label` when it stands without a word. |
| `StatusCounts`, `StatusLegend` | "6 weeks set · 2 in progress · 2 open" from counts by tone; a key of shapes and what they mean on this page. |
| `StatusStrip` | One segment per item (a week), tinted and shaped by tone. Each segment has its own accessible name and can link to its row. |
| `statusEdge(tone)` | Classes for a quiet 2px left edge in the tone's color on a row or cell. |
| `Flag`, `NEEDS_FILL` | Yellow. `Flag` is a pill for a date or a short label that needs the parent; `NEEDS_FILL` fills a calendar cell. |
| `TextLink` | Inline link; `arrow`, `external`, tone `muted`. |
| `Notice` | A message that must stand out: `info`, `warn`, `success`, `error`. |
| `EmptyState`, `Skeleton` | Nothing to show; loading. |
| `cx` | Joins class names. Pass layout classes (margin, width) through `className`, not colors or sizes. |
