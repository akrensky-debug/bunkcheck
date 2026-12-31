'use client'

import { useEffect, useState } from 'react'
import { useParams } from 'next/navigation'
import { Button, Container, Heading, List, ListRow, Meta, StatusMark, Text, TextLink, type StatusTone } from '@/components/ui'
import { confirmReporter, getReporter, heldToken, holdToken, stopReporter, type PendingAnswer, type ReporterView, type ReporterStatus } from '@/lib/checks'

const STATE: Record<ReporterStatus, { tone: StatusTone; label: string }> = {
  pending: { tone: 'caution', label: 'Not confirmed yet' },
  on: { tone: 'go', label: 'Confirmed' },
  stopped: { tone: 'neutral', label: 'Address deleted' },
  expired: { tone: 'stop', label: 'Link expired' },
}

function line(a: PendingAnswer) {
  const what = [a.camp_name, a.session_name, a.label].filter(Boolean).join(', ')
  return a.verdict === 'right'
    ? { what, said: `Still right: ${a.shown}` }
    : { what, said: `You said: ${a.says ?? ''} (the page says ${a.shown})` }
}

/** The page behind the parent-check email: see the answers, confirm them, or stop. Opening it changes nothing. */
export default function CheckPage() {
  const { token } = useParams<{ token: string }>()
  const [view, setView] = useState<ReporterView | null>(null)
  const [counted, setCounted] = useState(0)
  const [asking, setAsking] = useState(false)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    getReporter(token).then(setView).catch(e => setError((e as Error).message))
  }, [token])

  async function confirm() {
    setBusy(true)
    setError('')
    try {
      const before = view?.answers.length ?? 0
      setView(await confirmReporter(token))
      setCounted(before)
      holdToken(token)   // this browser's later answers count without another email
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setBusy(false)
    }
  }

  async function stop() {
    setBusy(true)
    setError('')
    try {
      setView(await stopReporter(token))
      if (heldToken() === token) holdToken(null)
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
        {error && <Text tone="muted">{error} You can send your answers again from the camp&rsquo;s page.</Text>}
      </Container>
    )
  }

  return (
    <Container size="narrow" className="space-y-8 py-16 sm:py-24">
      <header className="space-y-3">
        <Meta parts={['Your answers', view.email_hint]} />
        <Heading level="h1">
          {view.status === 'pending' ? 'Confirm what you told us'
            : view.stop_only ? 'Emails about your answers'
            : view.status === 'on' ? 'Thanks. Your answers count.'
            : view.status === 'expired' ? 'This link has expired'
            : 'Your address is deleted'}
        </Heading>
        {!view.stop_only && <StatusMark tone={STATE[view.status].tone} size="md">{STATE[view.status].label}</StatusMark>}
      </header>

      {(view.status === 'pending' || view.status === 'expired') && view.answers.length > 0 && (
        <List>
          {view.answers.map((a, i) => {
            const { what, said } = line(a)
            return (
              <ListRow key={i} density="compact">
                <p className="text-body font-semibold text-ink">{what}</p>
                <p className="text-small text-muted">{said}</p>
              </ListRow>
            )
          })}
        </List>
      )}

      {view.status === 'pending' && (
        <div className="space-y-3">
          <Text tone="muted">
            Press Confirm to count these answers. We use your address to count each parent once and to tell you what
            we find. We never show it or share it with the camp.
          </Text>
          <Button onClick={confirm} disabled={busy} size="lg">{busy ? 'Saving…' : 'Confirm'}</Button>
          <Text variant="small" tone="muted">Not you? Close this page and we won&rsquo;t count them.</Text>
        </div>
      )}

      {view.stop_only && (
        <Text tone="muted">
          We email this address when a person has looked at something you reported. To stop, delete your address
          below. Answers you confirmed stay, with no address attached.
        </Text>
      )}

      {view.status === 'on' && !view.stop_only && (
        <Text tone="muted">
          {counted > 0 ? `${counted === 1 ? 'Your answer is' : `Your ${counted} answers are`} in. ` : 'Nothing is waiting on this link. '}
          On this device, your next answers count without another email. A person checks every report on the
          camp&rsquo;s website within two working days.
        </Text>
      )}

      {view.status === 'expired' && (
        <Text tone="muted">
          Confirm links work for 7 days, so these answers didn&rsquo;t count. Send them again from the camp&rsquo;s page
          and we&rsquo;ll email a new link.
        </Text>
      )}

      {view.status === 'stopped' && (
        <Text tone="muted">
          We deleted your address and won&rsquo;t email it about your answers again. Answers you had confirmed stay,
          with no address attached.
        </Text>
      )}

      {error && <p role="alert" className="text-small text-error">{error}</p>}

      <div className="flex flex-wrap items-center gap-x-6 gap-y-2 border-t border-line pt-6 text-small">
        <TextLink href="/search" data-app-only>Find a camp</TextLink>
        {view.status !== 'stopped' && (
          asking ? (
            <span className="flex flex-wrap items-center gap-x-4 gap-y-2">
              <span className="text-ink">Delete your address? Answers you haven&rsquo;t confirmed go with it.</span>
              <Button variant="danger" onClick={stop} disabled={busy}>Delete it</Button>
              <Button variant="quiet" onClick={() => setAsking(false)}>Keep it</Button>
            </span>
          ) : (
            <Button variant="quiet" onClick={() => setAsking(true)}>Stop emails about my answers</Button>
          )
        )}
      </div>
    </Container>
  )
}
