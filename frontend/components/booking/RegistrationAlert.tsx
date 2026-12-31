'use client'

import { LastChecked } from '@/components/camp/LastChecked'
import { useEffect, useState } from 'react'
import { getCampRegistration, signUpForAlerts, type CampRegistration } from '@/lib/alerts'
import { countdown, fmtWhen, isDayOnly, isSoon, surelyOpen } from '@/lib/booking'
import { Button, Input, Notice, Section, Skeleton, StatusMark } from '@/components/ui'

/** "Email me when registration opens", on a camp's page. No account needed. */
export default function RegistrationAlert({ campId, campName }: { campId: string; campName: string }) {
  const [reg, setReg] = useState<CampRegistration | null>(null)
  const [looked, setLooked] = useState<'yes' | 'failed' | null>(null)
  const [email, setEmail] = useState('')
  const [busy, setBusy] = useState(false)
  const [sent, setSent] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    getCampRegistration(campId).then(r => { setReg(r); setLooked('yes') }).catch(() => { setReg(null); setLooked('failed') })
  }, [campId])

  const now = Date.now()
  // The summer parents are planning: this year until July, then next year (services/season.py).
  const today = new Date(now)
  const season = today.getMonth() < 6 ? today.getFullYear() : today.getFullYear() + 1
  const opens = reg?.verified && reg.opens_at ? surelyOpen(reg.opens_at) : null
  const closes = reg?.closes_at ? new Date(reg.closes_at).getTime() : null
  const isOpen = opens !== null && opens <= now && (closes === null || closes > now)
  const closed = opens !== null && opens <= now && closes !== null && closes <= now

  async function submit(e: React.FormEvent) {
    e.preventDefault()
    setBusy(true)
    setError('')
    try {
      await signUpForAlerts(campId, email)
      setSent(true)
    } catch (err) {
      setError((err as Error).message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <Section title="Registration" divided>
      {/* Until we've looked, say nothing: "not posted yet" in the page's HTML would be read by
          search engines as a fact about a camp whose date we do have. */}
      {!looked ? (
        <Skeleton className="h-6 w-1/2" />
      ) : looked === 'failed' ? (
        <p className="max-w-measure text-body text-ink">We couldn&rsquo;t look up the registration date just now. Check the camp&rsquo;s website.</p>
      ) : isOpen ? (
        <div className="max-w-measure space-y-1">
          <StatusMark tone={isSoon(reg!.closes_at, now) ? 'caution' : 'go'} size="md">
            {isSoon(reg!.closes_at, now) ? 'Open, closing soon' : 'Open now'}
          </StatusMark>
          <p className="text-body text-ink">Registration is open now.{closes ? ` It closes ${fmtWhen(reg!.closes_at!)}.` : ''}</p>
          {reg!.last_checked && <LastChecked check={reg!.last_checked} />}
        </div>
      ) : opens && opens > now ? (
        <div className="max-w-measure space-y-1">
          <StatusMark tone="needs" size="md">{isDayOnly(reg!.opens_at!) && countdown(reg!.opens_at!, now) === 'Opens today' ? 'Opens today' : isSoon(reg!.opens_at, now) ? 'Opens soon' : `${season} date posted`}</StatusMark>
          <p className="text-body text-ink">Registration opens <strong>{fmtWhen(reg!.opens_at!)}</strong>.</p>
          {reg!.last_checked && <LastChecked check={reg!.last_checked} />}
        </div>
      ) : closed ? (
        <div className="max-w-measure space-y-1">
          <StatusMark tone="stop" size="md">Registration closed</StatusMark>
          <p className="text-body text-ink">Registration for this season has closed.</p>
        </div>
      ) : (
        <div className="max-w-measure space-y-1">
          <StatusMark tone="neutral" size="md">{season} date not posted yet</StatusMark>
          <p className="text-body text-ink">
            {campName} hasn&rsquo;t posted when {season} registration opens. Most camps post between December and March.
          </p>
        </div>
      )}

      {looked && !isOpen && (sent ? (
        <Notice tone="success" className="mt-4 max-w-measure">
          Check your email for a link to confirm. Nothing else comes until you click it.
        </Notice>
      ) : (
        <form onSubmit={submit} className="mt-5 max-w-narrow space-y-2">
          <label htmlFor="alert-email" className="text-small font-semibold text-ink">
            Email me when registration opens
          </label>
          <div className="flex flex-col gap-2 sm:flex-row">
            <Input id="alert-email" type="email" required value={email} onChange={e => setEmail(e.target.value)}
              placeholder="you@example.com" autoComplete="email" className="sm:flex-1" />
            {/* sm:flex-1, not flex-1: stacked on a phone, flex-1 let the box shrink to 23px. */}
            <Button type="submit" disabled={busy} size="lg">
              {busy ? 'Sending…' : 'Tell me'}
            </Button>
          </div>
          <p className="text-caption text-muted">
            No account needed. We email when the date is announced, the day before, and when it opens. Unsubscribe any time.
          </p>
          {error && <p className="text-small text-error">{error}</p>}
        </form>
      ))}

      {reg && reg.alerts_waiting > 1 && (
        <p className="mt-4 text-caption text-muted">
          {reg.alerts_waiting} families are waiting to hear when registration opens.
        </p>
      )}
    </Section>
  )
}
