'use client'

import { useEffect, useState } from 'react'
import { endPlanShare, getPlanShare, makePlanShare, type PlanShare } from '@/lib/plan-share'
import { Button, Checkbox, Field, Heading, Input, Notice, Text } from '@/components/ui'

const day = (iso: string) => new Date(iso).toLocaleDateString('en-US', { month: 'long', day: 'numeric' })

/**
 * One link to the camps on the board, for friends (docs/summer-board.md, "Share with friends").
 * Names stay off until the parent ticks the box. The link shows once, when it's made.
 */
export function ShareWithFriends({ familyId }: { familyId: string }) {
  const [share, setShare] = useState<PlanShare | null | undefined>(undefined)
  const [names, setNames] = useState(false)
  const [url, setUrl] = useState('')
  const [copied, setCopied] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => { getPlanShare(familyId).then(setShare).catch(() => setShare(null)) }, [familyId])

  async function run(step: () => Promise<void>) {
    setBusy(true)
    setError('')
    setCopied(false)
    try { await step() } catch (e) { setError((e as Error).message) } finally { setBusy(false) }
  }
  const make = () => run(async () => {
    const made = await makePlanShare(familyId, names)
    setShare(made.share)
    setUrl(made.url)
  })
  const end = () => run(async () => {
    await endPlanShare(familyId)
    setShare(null)
    setUrl('')
  })
  async function copy() {
    try {
      await navigator.clipboard.writeText(url)
      setCopied(true)
    } catch {
      setError('Copying is blocked here. Press and hold the link to copy it.')
    }
  }

  if (share === undefined) return null
  return (
    <section className="max-w-narrow space-y-4 border-t border-line pt-6" aria-labelledby="share-friends">
      <div className="space-y-2">
        <Heading level="h3" id="share-friends">Going with friends?</Heading>
        <Text tone="muted">
          Send them a link to see which camps you picked, and which weeks. It leaves out ages, prices, notes, your
          town and the weeks you&rsquo;re away.
        </Text>
      </div>
      {share && (
        <Text variant="small">
          Your link is on until {day(share.expires_at)}. {share.show_names ? 'It shows first names.' : 'It doesn’t show names.'}{' '}
          {share.open_count === 0 ? 'Nobody has opened it yet.' : `Opened ${share.open_count} ${share.open_count === 1 ? 'time' : 'times'}.`}
        </Text>
      )}
      {url && (
        <div className="space-y-3">
          <Field label="Your link" hint="Copy it now. We can’t show it again, but you can make a new one.">
            {id => <Input id={id} readOnly value={url} onFocus={e => e.target.select()} />}
          </Field>
          <Button size="sm" onClick={copy}>{copied ? 'Copied' : 'Copy link'}</Button>
        </div>
      )}
      <div>
        <Checkbox checked={names} onChange={e => setNames(e.target.checked)}>
          Show my kids&rsquo; first names. Anyone with the link can see where they&rsquo;ll be, so send it only to people you trust.
        </Checkbox>
      </div>
      <div className="flex flex-wrap items-center gap-3">
        <Button variant="secondary" size="sm" disabled={busy} onClick={make}>
          {share ? 'Make a new link' : 'Make a link'}
        </Button>
        {share && <Button variant="quiet" size="sm" disabled={busy} onClick={end}>Turn it off</Button>}
      </div>
      {share && !url && <Text variant="small" tone="muted">A new link turns the old one off.</Text>}
      {error && <Notice tone="error">{error}</Notice>}
    </section>
  )
}
