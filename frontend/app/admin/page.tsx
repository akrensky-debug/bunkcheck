'use client'

import { useEffect, useState, type ReactNode } from 'react'
import { useSession } from '@/lib/auth'
import { getOverview, type Overview } from '@/lib/admin'
import { listJoin } from '@/lib/format'
import { Button, Container, EmptyState, Heading, List, ListRow, Meta, Section, Text, TextLink } from '@/components/ui'

const day = (ts: string | null) =>
  ts ? new Date(ts).toLocaleDateString(undefined, { month: 'short', day: 'numeric', year: 'numeric' }) : ''

const CLAIM_STATUS: Record<string, string> = {
  needs_review: 'Needs your review',
  pending: 'Code sent, not used yet',
  verified: 'Verified',
  rejected: 'Rejected',
}

const sentence = (key: string) => {
  const words = key.replace(/_/g, ' ')
  return words.charAt(0).toUpperCase() + words.slice(1)
}

function Figure({ label, value }: { label: string; value: number }) {
  return (
    <div>
      <dt className="text-small text-muted">{label}</dt>
      <dd className="font-display text-h2 text-ink">{value.toLocaleString()}</dd>
    </div>
  )
}

function Rows<T>({ items, empty, children }: { items: T[]; empty: string; children: (item: T, i: number) => ReactNode }) {
  if (!items.length) return <Text tone="muted" variant="small">{empty}</Text>
  return <List>{items.map((item, i) => <ListRow key={i} density="compact">{children(item, i)}</ListRow>)}</List>
}

export default function AdminPage() {
  const session = useSession()
  const [data, setData] = useState<Overview | null | undefined>(undefined)
  const [error, setError] = useState('')

  useEffect(() => {
    if (session === undefined) return
    if (!session) { setData(null); return }
    getOverview().then(setData).catch(e => { setError(e.message); setData(null) })
  }, [session])

  if (session === undefined || data === undefined) {
    return <Container size="narrow" className="py-16"><Text tone="muted">Loading…</Text></Container>
  }

  if (!session) {
    return (
      <Container size="narrow" className="py-10 sm:py-14">
        <EmptyState title="Sign in first." description="This page is for Bunkcheck staff."
          action={<Button href="/signin" variant="secondary">Sign in</Button>} />
      </Container>
    )
  }

  // Signed in, and the API says this page isn't for this account: the same as any missing page.
  if (!data) {
    return (
      <Container size="narrow" className="py-10 sm:py-14">
        <EmptyState title={error || 'We can’t find that page.'}
          action={<Button href="/" variant="secondary">Go to the home page</Button>} />
      </Container>
    )
  }

  const { counts, usage } = data
  const states = Object.entries(data.waitlist_by_state)
  const events = Object.entries(usage.events)

  return (
    <Container size="narrow" className="space-y-14 py-12 sm:py-16">
      <header className="space-y-3">
        <Heading level="h1">Admin</Heading>
        <Text tone="muted">What has come in. This page only reads; it changes nothing.</Text>
      </header>

      <dl className="grid grid-cols-2 gap-x-8 gap-y-6 sm:grid-cols-3">
        <Figure label="On the waitlist" value={counts.waitlist} />
        <Figure label="Camp submissions to review" value={counts.submissions_pending} />
        <Figure label="Claims to review" value={counts.claims_needing_review} />
        <Figure label="Registration alerts" value={counts.alerts} />
        <Figure label="Camps listed" value={counts.camps_listed} />
      </dl>

      <Section title="Waitlist" divided
        description={states.length ? listJoin(states.map(([s, n]) => (s === 'Not given' ? `${n} with no state` : `${n} in ${s}`))) : undefined}>
        <Rows items={data.waitlist} empty="Nobody has joined yet.">
          {w => (
            <>
              <Text className="break-all">{w.email}</Text>
              <Meta parts={[
                [w.town, w.state].filter(Boolean).join(', '),
                w.kids_ages.length ? `Kids ${listJoin(w.kids_ages.map(String))}` : null,
                day(w.created_at),
              ]} />
            </>
          )}
        </Rows>
        {counts.waitlist > data.waitlist_shown && (
          <Text tone="muted" variant="small" className="mt-4">
            Showing the newest {data.waitlist_shown} of {counts.waitlist.toLocaleString()}.
          </Text>
        )}
      </Section>

      <Section title="Camp submissions" divided>
        <Rows items={data.submissions} empty="No camp has been submitted.">
          {s => (
            <>
              <Text>{s.name}</Text>
              <Meta parts={[
                [s.city, s.state].filter(Boolean).join(', '),
                sentence(s.status),
                [s.contact_name, s.email].filter(Boolean).join(', '),
                day(s.created_at),
              ]} />
              {s.website_url && <TextLink href={s.website_url} external tone="muted" className="text-small break-all">{s.website_url}</TextLink>}
            </>
          )}
        </Rows>
      </Section>

      <Section title="Listing claims" divided>
        <Rows items={data.claims} empty="No listing has been claimed.">
          {c => (
            <>
              <Text>{c.camp_name || 'A camp that is no longer listed'}</Text>
              <Meta parts={[
                CLAIM_STATUS[c.status] ?? sentence(c.status),
                [c.name, c.role].filter(Boolean).join(', '),
                <span key="email" className="break-all">{c.email}</span>,
                day(c.created_at),
              ]} />
            </>
          )}
        </Rows>
      </Section>

      <Section title="Registration alerts" divided>
        <Rows items={data.alerts} empty="Nobody has asked for an alert.">
          {a => (
            <>
              <Text className="break-all">{a.email}</Text>
              <Meta parts={[
                a.camp_name,
                a.unsubscribed_at ? 'Stopped' : a.confirmed_at ? 'Confirmed' : 'Not confirmed yet',
                day(a.created_at),
              ]} />
            </>
          )}
        </Rows>
      </Section>

      <Section title={`The last ${usage.days} days`} divided>
        <Rows items={events} empty="Nothing recorded.">
          {([name, n]) => (
            <div className="flex items-baseline justify-between gap-4">
              <Text>{sentence(name)}</Text>
              <Text tone="muted" className="tabular-nums">{n.toLocaleString()}{usage.capped ? ' or more' : ''}</Text>
            </div>
          )}
        </Rows>
      </Section>

      <Text tone="muted" variant="small">As of {new Date(data.generated_at).toLocaleString()}.</Text>
    </Container>
  )
}
