'use client'

import { useCallback, useEffect, useState } from 'react'
import { useParams } from 'next/navigation'
import { Button, Container, Heading, Notice, Text } from '@/components/ui'
import { apiFetch } from '@/lib/net'

const API = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

interface Snapshot {
  camp: Record<string, string | number | null>
  sessions: Array<{ name: string | null; start_date: string; end_date: string; price: number | null; availability: string | null }>
}

interface View {
  camp_name: string
  city: string | null
  snapshot: Snapshot
  changed_since_sent: boolean
  /** Which version is on screen; sent back with the answer. */
  version?: string
}

const LABELS: Record<string, string> = {
  name: 'Name', city: 'Town', state: 'State', camp_type: 'Type', age_min: 'Youngest age', age_max: 'Oldest age',
  grade_min: 'Lowest grade', grade_max: 'Highest grade', price_per_week: 'Price per week',
  website_url: 'Website', registration_url: 'Registration page',
}

function fmt(field: string, value: string | number): string {
  if (field === 'price_per_week') return `$${value}`
  if (field === 'camp_type') return ({ day: 'Day camp', sleepaway: 'Sleepaway camp', specialty: 'Specialty program' } as Record<string, string>)[String(value)] ?? String(value)
  return String(value)
}

function fmtDate(d: string) {
  return new Date(d + 'T00:00:00').toLocaleDateString(undefined, { month: 'short', day: 'numeric', year: 'numeric' })
}

/** The camp owner's page behind the listing email. Opening it changes nothing; the buttons do. */
export default function ConfirmListingPage() {
  const { token } = useParams<{ token: string }>()
  const [view, setView] = useState<View | null>(null)
  const [error, setError] = useState('')
  const [done, setDone] = useState<'confirmed' | 'removed' | null>(null)
  const [justChanged, setJustChanged] = useState(false)
  const [busy, setBusy] = useState(false)
  const [confirmRemove, setConfirmRemove] = useState(false)

  const load = useCallback(() => (
    apiFetch(`${API}/api/v1/owners/confirm/${token}`, { cache: 'no-store' })
      .then(async r => (r.ok ? setView(await r.json()) : setError((await r.json().catch(() => ({}))).detail || 'This link has expired or was already used.')))
      .catch(() => setError('We could not load this page. Please try again.'))
  ), [token])

  useEffect(() => { load() }, [load])

  async function answer(a: 'confirm' | 'remove') {
    setBusy(true)
    setError('')
    try {
      const r = await apiFetch(`${API}/api/v1/owners/confirm/${token}`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ answer: a, version: view?.version }),
      })
      const body = await r.json().catch(() => ({}))
      if (!r.ok) throw new Error(body.detail || 'Something went wrong.')
      if (body.outcome === 'changed') {
        // The listing moved while this page was open: show the new version and let them answer again.
        await load()
        setJustChanged(true)
        window.scrollTo({ top: 0 })
      } else {
        setDone(body.outcome)
      }
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <Container size="narrow" className="space-y-10 py-16 sm:py-24">
      {done === 'confirmed' && (
        <Message title="Thank you. Your listing is confirmed.">
          Parents now see &ldquo;confirmed by the camp&rdquo; with today&rsquo;s date. If anything changes, reply to any
          email from us and a person will update it.
        </Message>
      )}
      {done === 'removed' && (
        <Message title={`${view?.camp_name ?? 'Your camp'} is off Bunkcheck.`}>
          Parents won&rsquo;t see it in search or on our pages. If that was a mistake, reply to the email and a person
          will put it back.
        </Message>
      )}

      {!done && !view && (
        <Message title={error ? 'This link no longer works' : 'Loading…'}>{error}</Message>
      )}

      {!done && view && (
        <>
          <header className="space-y-3">
            <Text tone="muted" variant="small">Your listing on Bunkcheck</Text>
            <Heading level="h1">{view.camp_name}</Heading>
            <Text tone="muted">
              This is what parents see. Is it right? No login, no fee to be listed, nothing to install.
            </Text>
          </header>

          {(justChanged || view.changed_since_sent) && (
            <Notice tone="warn">
              {justChanged
                ? 'This listing changed while you had the page open, so nothing is confirmed yet. Here’s the new version. Is it right?'
                : 'We updated this listing after we emailed you. This is the current version.'}
            </Notice>
          )}

          <section>
            <dl className="divide-y divide-line border-y border-line">
              {Object.entries(view.snapshot.camp).filter(([, v]) => v !== null && v !== '').map(([k, v]) => (
                <div key={k} className="grid grid-cols-3 gap-2 py-3 text-small">
                  <dt className="text-muted">{LABELS[k] ?? k}</dt>
                  <dd className="col-span-2 text-ink break-words">{fmt(k, v as string | number)}</dd>
                </div>
              ))}
            </dl>
            {view.snapshot.sessions.length > 0 && (
              <div className="mt-8">
                <Heading level="h3" as="h2" className="mb-3">Sessions</Heading>
                <ul className="text-small text-ink space-y-1">
                  {view.snapshot.sessions.map((s, i) => (
                    <li key={i}>
                      {s.name ? `${s.name} · ` : ''}{fmtDate(s.start_date)} to {fmtDate(s.end_date)}
                      {s.price !== null ? ` · $${s.price}` : ''}
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </section>

          {(view.version || !view.changed_since_sent) && (
            <div className="space-y-3">
              <Button onClick={() => answer('confirm')} disabled={busy} size="lg" block>
                {busy ? 'Saving…' : 'Looks right'}
              </Button>
              <p className="text-center text-small text-muted">
                Something wrong? Reply to the email with the fix and a person will change it.
              </p>
            </div>
          )}

          <div className="border-t border-line pt-6 text-small">
            {confirmRemove ? (
              <div className="flex flex-wrap items-center gap-4">
                <span className="text-ink">Take {view.camp_name} off Bunkcheck?</span>
                <Button variant="danger" onClick={() => answer('remove')} disabled={busy}>Yes, take it down</Button>
                <Button variant="quiet" onClick={() => setConfirmRemove(false)}>Keep it</Button>
              </div>
            ) : (
              <Button variant="quiet" onClick={() => setConfirmRemove(true)}>
                I&rsquo;d rather not be listed
              </Button>
            )}
          </div>
          {error && <p className="text-small text-error">{error}</p>}
        </>
      )}
    </Container>
  )
}

function Message({ title, children }: { title: string; children?: React.ReactNode }) {
  return (
    <div className="space-y-3">
      <Heading level="h1">{title}</Heading>
      {children && <Text tone="muted">{children}</Text>}
    </div>
  )
}
