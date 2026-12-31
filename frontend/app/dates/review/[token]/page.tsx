'use client'

import { useEffect, useState } from 'react'
import { useParams } from 'next/navigation'
import { Button, Container, Field, Heading, Input, Meta, Notice, Text, TextLink } from '@/components/ui'
import { apiFetch } from '@/lib/net'

const API = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'
const NAME = 'bunkcheck.reviewerName'

interface View {
  status: 'new' | 'emailed' | 'applied' | 'rejected'
  camp: { id?: string; name?: string; slug?: string | null; city?: string; state?: string }
  when: string
  opens_for: string | null
  quote: string
  note: string | null
  url: string
  found_at: string
  handled_by: string | null
  calendar_now: { opens_at: string; verified: boolean } | null
}

const fmt = (ts: string) =>
  new Date(ts).toLocaleString('en-US', { timeZone: 'America/New_York', weekday: 'short', month: 'short', day: 'numeric', year: 'numeric', hour: 'numeric', minute: '2-digit' })

/**
 * The page behind each date in the re-read's email (campfinder/watch). It shows the date, the
 * camp's own words and a link to its page. Opening it changes nothing; "Put it on the calendar"
 * makes it a checked date, and parents who hearted the camp hear about it.
 */
export default function ReviewDatePage() {
  const { token } = useParams<{ token: string }>()
  const [view, setView] = useState<View | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [name, setName] = useState('')

  useEffect(() => {
    try { setName(localStorage.getItem(NAME) || '') } catch { /* private window */ }
    apiFetch(`${API}/api/v1/registration-findings/${token}`, { cache: 'no-store' })
      .then(async r => (r.ok ? setView(await r.json()) : setError((await r.json().catch(() => ({}))).detail || 'This link has expired.')))
      .catch(() => setError('We could not load this page. Try again.'))
  }, [token])

  async function act(action: 'apply' | 'reject') {
    setBusy(true)
    setError('')
    try { localStorage.setItem(NAME, name.trim()) } catch { /* private window */ }
    try {
      const r = await apiFetch(`${API}/api/v1/registration-findings/${token}/${action}`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ by: name.trim() }),
      })
      const body = await r.json().catch(() => ({}))
      if (!r.ok) throw new Error(typeof body.detail === 'string' ? body.detail : 'Add your name, then try again.')
      setView(body)
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setBusy(false)
    }
  }

  if (!view) {
    return (
      <Container size="narrow" className="space-y-3 py-16 sm:py-24">
        <Heading level="h1">{error ? 'This link no longer works' : 'Loading…'}</Heading>
        {error && <Text tone="muted">{error}</Text>}
      </Container>
    )
  }

  const open = view.status === 'new' || view.status === 'emailed'
  const campPage = view.camp.slug || view.camp.id ? `/camps/${view.camp.slug || view.camp.id}` : null
  return (
    <Container size="narrow" className="space-y-8 py-12 sm:py-16">
      <header className="space-y-2">
        <Meta parts={[[view.camp.city, view.camp.state].filter(Boolean).join(', '), 'Found by the re-read']} />
        <Heading level="h1">{view.camp.name || 'A camp'}</Heading>
      </header>

      <section className="space-y-3">
        <p className="text-lead text-ink">
          Registration opens <strong>{view.when}</strong>{view.opens_for ? ` for ${view.opens_for}` : ''}.
        </p>
        <blockquote className="border-l-2 border-line pl-4 text-ink">&ldquo;{view.quote}&rdquo;</blockquote>
        {view.note && <Text variant="small" tone="muted">{view.note}</Text>}
        <Text variant="small">
          <TextLink href={view.url} external>Open the camp&rsquo;s page</TextLink> and find these words before you decide.
        </Text>
        <Text variant="small" tone="muted">
          {view.calendar_now
            ? `On the calendar now: ${fmt(view.calendar_now.opens_at)}${view.calendar_now.verified ? '' : ' (found earlier, not checked)'}.`
            : 'Not on the calendar yet.'}
        </Text>
      </section>

      {open ? (
        <section className="space-y-4 border-t border-line pt-6">
          <Field label="Your name, for the change log" htmlFor="reviewer">
            <Input id="reviewer" value={name} onChange={e => setName(e.target.value)} autoComplete="name" />
          </Field>
          {error && <Notice tone="error">{error}</Notice>}
          <div className="flex flex-wrap gap-3">
            <Button onClick={() => act('apply')} disabled={busy || name.trim().length < 2}>Put it on the calendar</Button>
            <Button variant="secondary" onClick={() => act('reject')} disabled={busy || name.trim().length < 2}>It&rsquo;s wrong</Button>
          </div>
          <Text variant="small" tone="muted">
            Putting it on the calendar emails every parent who saved this camp. Nothing goes out before you press it.
          </Text>
        </section>
      ) : (
        <Notice tone={view.status === 'applied' ? 'success' : 'info'}>
          {view.status === 'applied'
            ? <>On the calendar, checked by {view.handled_by}. Parents who saved this camp will hear about it within the hour.{' '}
                {campPage && <TextLink href={campPage}>See the camp page</TextLink>}</>
            : <>Marked wrong by {view.handled_by}. The calendar stays as it was.</>}
        </Notice>
      )}
    </Container>
  )
}
