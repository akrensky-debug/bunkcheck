import type { Metadata } from 'next'
import { Button, Container, Heading, List, Meta, Notice, Section, StatusMark, Text, TextLink } from '@/components/ui'
import { SITE_URL, SUPPORT_EMAIL } from '@/lib/site'
import HeartButton from '@/components/HeartButton'
import SavedCamps from './SavedCamps'

// The public registration calendar. Server-rendered so search engines and a parent's first
// visit see the dates; public on www (not in lib/site-mode.ts GATED). Only dates a person
// checked against the camp's own site, the same rule as the alerts (docs/registration-alerts.md).

const API = process.env.NEXT_PUBLIC_API_URL
  || (process.env.VERCEL ? 'https://api-production-4a03.up.railway.app' : 'http://localhost:8000')
const TZ = 'America/New_York'
// Served from our own domain (next.config.js rewrites it to the API), so the subscription
// survives an API move.
const FEED = `${SITE_URL}/registration-dates.ics`.replace(/^https:/, 'webcal:')
const GOOGLE = `https://calendar.google.com/calendar/r?cid=${encodeURIComponent(FEED)}`

export const metadata: Metadata = {
  title: 'Summer camp registration dates 2027: Providence and Boston | Bunkcheck',
  description: 'When registration opens for summer 2027 at camps around Providence and Boston. Every date '
    + 'is from the camp’s own site. Add them all to your calendar.',
  alternates: { canonical: '/registration-dates' },
}

// Rendered on each visit from data cached for 10 minutes. A page built while the API was down
// would otherwise keep saying the dates didn't load until its next rebuild.
export const dynamic = 'force-dynamic'
const FRESH_FOR = 600

interface Opening {
  id: string
  camp_id: string
  slug: string | null
  name: string
  city: string | null
  state: string | null
  opens_at: string
  has_time: boolean
  status: 'open' | 'upcoming'
  opens_for: string | null
  source_url: string | null
  checked_on: string | null
  from_owner: boolean
}

interface Waiting {
  camp_id: string
  slug: string | null
  name: string
  city: string | null
  state: string | null
}

async function load(): Promise<{ openings: Opening[]; not_posted: Waiting[] } | null> {
  try {
    const res = await fetch(`${API}/api/v1/registration/calendar`, { next: { revalidate: FRESH_FOR } })
    if (!res.ok) return null
    const body = await res.json()
    return { openings: body.openings ?? [], not_posted: body.not_posted ?? [] }
  } catch {
    return null
  }
}

const fmt = (o: Intl.DateTimeFormatOptions) => new Intl.DateTimeFormat('en-US', { timeZone: TZ, ...o })
const DAY = fmt({ weekday: 'short', month: 'short', day: 'numeric' })
const TIME = fmt({ hour: 'numeric', minute: '2-digit' })
const MONTH = fmt({ month: 'long', year: 'numeric' })
// "2026-11-13" is a calendar day, not an instant: format it at noon UTC so no zone moves it.
const CHECKED = new Intl.DateTimeFormat('en-US', { timeZone: 'UTC', month: 'short', day: 'numeric' })

function when(o: Opening) {
  const d = new Date(o.opens_at)
  return o.has_time ? `${DAY.format(d)}, ${TIME.format(d).toLowerCase()}` : DAY.format(d)
}

function byMonth(rows: Opening[]) {
  const groups: Array<{ month: string; rows: Opening[] }> = []
  for (const o of rows) {
    const month = MONTH.format(new Date(o.opens_at))
    const last = groups[groups.length - 1]
    if (last?.month === month) last.rows.push(o)
    else groups.push({ month, rows: [o] })
  }
  return groups
}

function Row({ o }: { o: Opening }) {
  const source = o.from_owner
    ? 'Confirmed by the camp'
    : o.checked_on
      ? `Checked ${CHECKED.format(new Date(`${o.checked_on}T12:00:00Z`))} on the camp’s site`
      : 'From the camp’s site'
  return (
    <li className="flex items-start gap-2">
      <a href={`/camps/${o.slug || o.camp_id}`} className="block min-w-0 flex-1 rounded-md px-3 py-5 transition-colors duration-150 hover:bg-tint active:bg-tint">
        <div className="flex flex-wrap items-start justify-between gap-x-6 gap-y-2">
          <div className="min-w-0">
            <p className="font-semibold text-ink">{o.name}</p>
            <Meta parts={[[o.city, o.state].filter(Boolean).join(', '), o.opens_for && `For ${o.opens_for}`, source]} />
          </div>
          {o.status === 'open' ? (
            <span className="flex flex-col items-end gap-1">
              <StatusMark tone="go" size="md">Open now</StatusMark>
              <span className="text-caption text-muted">Opened {DAY.format(new Date(o.opens_at))}</span>
            </span>
          ) : (
            <span className="rounded-pill bg-highlight px-3 py-1 text-small font-semibold text-ink">Opens {when(o)}</span>
          )}
        </div>
      </a>
      <HeartButton campId={o.camp_id} campName={o.name} className="pt-4" />
    </li>
  )
}

export default async function RegistrationDatesPage() {
  const data = await load()
  const rows = data?.openings ?? null
  const waiting = data?.not_posted ?? []
  const open = (rows ?? []).filter(o => o.status === 'open')
  const ahead = (rows ?? []).filter(o => o.status === 'upcoming')

  return (
    <Container size="narrow" className="space-y-12 py-12 sm:py-16">
      <header className="space-y-4">
        <Heading level="h1">When camp registration opens</Heading>
        <Text tone="muted">
          Summer 2027 registration dates for camps around Providence and Boston. Every date comes from
          the camp&rsquo;s own site, and we check it before it goes up here. Times are Eastern.
        </Text>
        <div className="flex flex-wrap gap-3">
          <Button href={GOOGLE} external variant="primary">Add to Google Calendar</Button>
          <Button href={FEED} variant="secondary">Add to Apple or Outlook</Button>
        </div>
        <Text variant="small" tone="muted">
          The calendar updates itself as camps post new dates. Tap the heart on a camp and we&rsquo;ll email you when its date is posted, the day before it opens, and when it opens.
        </Text>
      </header>

      {rows !== null && (
        <ul className="grid gap-2 text-small sm:grid-cols-3" aria-label="Where camps stand">
          <li className="rounded-md border border-line bg-surface px-4 py-3">
            <StatusMark tone="go" size="md">Open now</StatusMark>
            <p className="mt-1 text-muted">{open.length} taking registrations</p>
          </li>
          <li className="rounded-md border border-line bg-surface px-4 py-3">
            <StatusMark tone="caution" size="md">2027 date posted</StatusMark>
            <p className="mt-1 text-muted">{ahead.length} with an opening day ahead</p>
          </li>
          <li className="rounded-md border border-line bg-surface px-4 py-3">
            <StatusMark tone="neutral" size="md">Not posted yet</StatusMark>
            <p className="mt-1 text-muted">{waiting.length} around Providence, no 2027 date</p>
          </li>
        </ul>
      )}

      <SavedCamps />

      {rows === null && <Notice tone="error">The dates didn&rsquo;t load. Try again in a minute.</Notice>}

      {rows !== null && !open.length && !ahead.length && (
        <Notice>
          No checked dates yet. Camps post 2027 dates between November and March, and we add each one
          once it&rsquo;s checked.
        </Notice>
      )}

      {open.length > 0 && (
        <Section title="Open for registration now" description={'These opened in the last two weeks. Register on the camp\u2019s own site.'}>
          <List>{open.map(o => <Row key={o.id} o={o} />)}</List>
        </Section>
      )}

      {ahead.length > 0 && (
        <Section title="2027 dates posted" description="Registration opens on these days. Times are Eastern.">
          <div className="space-y-8">
            {byMonth(ahead).map(g => (
              <div key={g.month}>
                <Heading level="h3">{g.month}</Heading>
                <List className="mt-2">{g.rows.map(o => <Row key={o.id} o={o} />)}</List>
              </div>
            ))}
          </div>
        </Section>
      )}

      {waiting.length > 0 && (
        <Section
          divided
          title="2027 dates not posted yet"
          description={`${waiting.length} ${waiting.length === 1 ? 'camp' : 'camps'} around Providence ${waiting.length === 1 ? 'hasn\u2019t' : 'haven\u2019t'} posted a 2027 date we\u2019ve checked. Most post between December and March. Tap the heart and we\u2019ll email you the day its date goes up.`}
        >
          <details className="group">
            <summary className="cursor-pointer text-small font-semibold text-ink">Show all {waiting.length}</summary>
            <List className="mt-3">
              {waiting.map(c => (
                <li key={c.camp_id} className="flex items-center gap-2">
                  <a href={`/camps/${c.slug || c.camp_id}`} className="block min-w-0 flex-1 rounded-md px-3 py-3 transition-colors duration-150 hover:bg-tint active:bg-tint">
                    <span className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
                      <span className="min-w-0 text-ink">{c.name}</span>
                      <StatusMark tone="neutral">Not posted yet</StatusMark>
                    </span>
                    <Meta parts={[[c.city, c.state].filter(Boolean).join(', ')]} />
                  </a>
                  <HeartButton campId={c.camp_id} campName={c.name} />
                </li>
              ))}
            </List>
          </details>
        </Section>
      )}

      <Section divided title="Missing a camp?">
        <Text tone="muted">
          Tell us which camp, or if you run one, send us your 2027 date:{' '}
          <TextLink href={`mailto:${SUPPORT_EMAIL}`}>{SUPPORT_EMAIL}</TextLink>. Camps can also{' '}
          <TextLink href="/operators">list for free</TextLink>.
        </Text>
      </Section>
    </Container>
  )
}
