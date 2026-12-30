'use client'

import { useEffect, useId, useRef, useState } from 'react'
import { firstHeart, heartKey, listHearts, onHeartsChanged, rememberedEmail, setHeart } from '@/lib/hearts'
import { Button, Icon, Input, Text, cx } from '@/components/ui'

/**
 * The heart on a camp. Tap it and we email when the camp posts its registration date, the day
 * before it opens, and when it opens. The first heart on a device asks for an email and sends one
 * confirm link; after that every heart is one tap (lib/hearts.ts).
 */
export default function HeartButton({ campId, campName, size = 'md', className }: {
  campId: string
  campName: string
  size?: 'md' | 'lg'
  className?: string
}) {
  const [on, setOn] = useState(false)
  const [open, setOpen] = useState(false)
  const [email, setEmail] = useState('')
  const [busy, setBusy] = useState(false)
  const [sent, setSent] = useState(false)
  const [error, setError] = useState('')
  const panel = useRef<HTMLDivElement>(null)
  const panelId = useId()

  useEffect(() => {
    const load = () => listHearts().then(list => setOn(list.some(c => c.camp_id === campId)))
    load()
    return onHeartsChanged(() => listHearts().then(list => setOn(list.some(c => c.camp_id === campId))))
  }, [campId])

  useEffect(() => {
    if (!open) return
    const close = (e: MouseEvent | KeyboardEvent) => {
      if (e instanceof KeyboardEvent ? e.key === 'Escape' : !panel.current?.parentElement?.contains(e.target as Node)) setOpen(false)
    }
    document.addEventListener('mousedown', close)
    document.addEventListener('keydown', close)
    return () => { document.removeEventListener('mousedown', close); document.removeEventListener('keydown', close) }
  }, [open])

  async function tap(e: React.MouseEvent) {
    e.preventDefault()
    e.stopPropagation()
    setError('')
    if (!heartKey()) {
      setEmail(rememberedEmail() || '')
      setSent(false)
      setOpen(o => !o)
      return
    }
    const next = !on
    setOn(next)
    try {
      await setHeart(campId, next)
    } catch (err) {
      setOn(!next)
      if ((err as { status?: number }).status === 401) { setOpen(true); setSent(false) }
      else setError((err as Error).message)
    }
  }

  async function submit(e: React.FormEvent) {
    e.preventDefault()
    setBusy(true)
    setError('')
    try {
      await firstHeart(campId, email)
      setSent(true)
    } catch (err) {
      setError((err as Error).message)
    } finally {
      setBusy(false)
    }
  }

  const label = on ? `Saved: ${campName}. Tap to stop emails` : `Save ${campName} and get its registration dates`
  return (
    <div className={cx('relative', className)}>
      <button
        type="button"
        onClick={tap}
        aria-pressed={on}
        aria-label={label}
        aria-expanded={open}
        aria-controls={open ? panelId : undefined}
        title={on ? 'Saved' : 'Save'}
        className={cx(
          'press hit inline-flex items-center justify-center rounded-pill border border-line bg-surface transition-colors duration-150 hover:border-ink',
          size === 'lg' ? 'h-11 w-11' : 'h-9 w-9',
          on ? 'text-stop' : 'text-ink', // ui-check-ignore: a saved heart is red, the convention parents know from listing sites
        )}
      >
        <Icon name="heart" size={size === 'lg' ? 20 : 16} fill={on ? 'currentColor' : 'none'} />
      </button>
      {error && !open && <Text variant="small" tone="muted" className="absolute right-0 top-full mt-1 w-56">{error}</Text>}

      {open && (
        <div
          id={panelId}
          ref={panel}
          role="dialog"
          aria-label={`Save ${campName}`}
          className="absolute right-0 top-full z-20 mt-2 w-72 space-y-3 rounded-md border border-line bg-surface p-4 text-left shadow-soft"
        >
          {sent ? (
            <>
              <p className="font-semibold text-ink">Check your email</p>
              <Text variant="small" tone="muted">
                Confirm the link we sent to {email.trim()}. Once you do, every heart on this device saves with one tap.
              </Text>
              <Button variant="quiet" onClick={() => setOpen(false)}>Close</Button>
            </>
          ) : (
            <form onSubmit={submit} className="space-y-3">
              <p className="font-semibold text-ink">Save {campName}</p>
              <Text variant="small" tone="muted">
                We&rsquo;ll email you when it posts its 2027 registration date, the day before it opens, and when it opens.
                No account needed.
              </Text>
              <Input
                id={`${panelId}-email`}
                type="email"
                required
                autoComplete="email"
                placeholder="you@example.com"
                value={email}
                onChange={e => setEmail(e.target.value)}
                aria-label="Your email"
              />
              {error && <Text variant="small" tone="muted">{error}</Text>}
              <Button type="submit" disabled={busy || !email.trim()} block>{busy ? 'Saving…' : 'Save and email me'}</Button>
            </form>
          )}
        </div>
      )}
    </div>
  )
}
