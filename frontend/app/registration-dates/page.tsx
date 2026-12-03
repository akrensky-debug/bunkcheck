import type { Metadata } from 'next'
import { Button, Container, Heading, List, ListRow, Meta, Notice, Section, Text, TextLink } from '@/components/ui'
import { SITE_URL, SUPPORT_EMAIL } from '@/lib/site'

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

export const revalidate = 1800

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
    const res = await fetch(`${API}/api/v1/registration/calendar`, { next: { revalidate } })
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
    <ListRow href={`/camps/${o.slug || o.camp_id}`}>
      <div className="flex flex-wrap items-start justify-between gap-x-6 gap-y-2">
        <div className="min-w-0">
          <p className="font-semibold text-ink">{o.name}</p>
          <Meta parts={[[o.city, o.state].filter(Boolean).join(', '), o.opens_for && `For ${o.opens_for}`, source]} />
        </div>
        <span className="rounded-pill bg-highlight px-3 py-1 text-small font-semibold text-ink">
          {o.status === 'open' ? `Opened ${DAY.format(new Date(o.opens_at))}` : when(o)}
        </span>
      </div>
    </ListRow>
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
          The calendar updates itself as camps post new dates. Open a camp to get an email the day before it opens.
        </Text>
      </header>

      {rows === null && <Notice tone="error">The dates didn&rsquo;t load. Try again in a minute.</Notice>}

      {rows !== null && !open.length && !ahead.length && (
        <Notice>
          No checked dates yet. Camps post 2027 dates between November and March, and we add each one
          once it&rsquo;s checked.
        </Notice>
      )}

      {open.length > 0 && (
        <Section title="Open now" description={'Registration opened in the last two weeks. Register on the camp\u2019s own site.'}>
          <List>{open.map(o => <Row key={o.id} o={o} />)}</List>
        </Section>
      )}

      {byMonth(ahead).map(g => (
        <Section key={g.month} title={g.month}>
          <List>{g.rows.map(o => <Row key={o.id} o={o} />)}</List>
        </Section>
      ))}

      {waiting.length > 0 && (
        <Section
          divided
          title="Not posted yet"
          description={`${waiting.length} camps around Providence haven\u2019t posted a 2027 date we\u2019ve checked. Most post between December and March. Open one to get an email the day its date goes up.`}
        >
          <details className="group">
            <summary className="cursor-pointer text-small font-semibold text-ink">Show all {waiting.length}</summary>
            <List className="mt-3">
              {waiting.map(c => (
                <ListRow key={c.camp_id} density="compact" href={`/camps/${c.slug || c.camp_id}#registration`}>
                  <div className="flex flex-wrap items-baseline justify-between gap-x-6 gap-y-1">
                    <span className="min-w-0 text-ink">{c.name}</span>
                    <Meta as="span" parts={[[c.city, c.state].filter(Boolean).join(', '), 'Tell me when it\u2019s posted']} />
                  </div>
                </ListRow>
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
