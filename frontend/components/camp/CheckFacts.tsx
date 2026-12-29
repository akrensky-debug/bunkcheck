'use client'

import { useEffect, useId, useMemo, useState } from 'react'
import { useSession } from '@/lib/auth'
import { track } from '@/lib/analytics'
import {
  BASIS, SAYS_MAX, factKey, factNote, factValue, getCampChecks, getReporter, heldToken, holdToken, isLink, sendChecks,
  type Answer, type Basis, type FactCheck, type Verdict,
} from '@/lib/checks'
import { Button, ChoiceChip, Field, Input, Notice, Select, Text, TextLink, Textarea } from '@/components/ui'

interface Draft { verdict: Verdict; says: string; basis: Basis | ''; link: string }

/**
 * "Know this camp?" under Quick facts: one line that opens the facts this page shows, each with
 * "Still right" and "This is wrong". A report goes to a person and changes nothing by itself
 * (docs/parent-checks.md). Nothing is sent until the parent presses Send.
 */
export default function CheckFacts({ campId, campName }: { campId: string; campName: string }) {
  const panel = useId()
  const session = useSession()
  const [open, setOpen] = useState(false)
  const [facts, setFacts] = useState<FactCheck[] | null>(null)
  const [drafts, setDrafts] = useState<Record<string, Draft>>({})
  const [email, setEmail] = useState('')
  const [token, setToken] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [sent, setSent] = useState<null | { emailed: boolean; reports: number }>(null)

  // Loaded with the page, not on open: a count or "checking with the camp" shows without a tap.
  useEffect(() => {
    getCampChecks(campId).then(setFacts).catch(e => setError((e as Error).message))
  }, [campId])

  useEffect(() => {
    if (!open) return
    // A token this browser kept from an earlier confirm. If the link has since been replaced or
    // stopped, forget it and ask for the address again.
    const held = heldToken()
    if (held) getReporter(held).then(v => (v.status === 'stopped' ? holdToken(null) : setToken(held))).catch(() => holdToken(null))
  }, [open])

  const groups = useMemo(() => {
    const camp = (facts ?? []).filter(f => !f.session_id)
    const sessions = new Map<string, { name: string; facts: FactCheck[] }>()
    for (const f of facts ?? []) {
      if (!f.session_id) continue
      const g = sessions.get(f.session_id) ?? { name: f.session_name || 'Session', facts: [] }
      g.facts.push(f)
      sessions.set(f.session_id, g)
    }
    return { camp, sessions: [...sessions.values()] }
  }, [facts])

  const noted = (facts ?? []).filter(f => factNote(f))
  const picked = (facts ?? []).filter(f => drafts[factKey(f)])
  const anyRight = picked.some(f => drafts[factKey(f)].verdict === 'right')
  const proven = !!session || !!token

  function pick(fact: FactCheck, verdict: Verdict) {
    setError('')
    setDrafts(d => {
      const key = factKey(fact)
      const next = { ...d }
      if (d[key]?.verdict === verdict) delete next[key]
      else next[key] = { verdict, says: d[key]?.says ?? '', basis: d[key]?.basis ?? '', link: d[key]?.link ?? '' }
      return next
    })
  }
  const edit = (fact: FactCheck, change: Partial<Draft>) =>
    setDrafts(d => ({ ...d, [factKey(fact)]: { ...d[factKey(fact)], ...change } }))

  async function send(e: React.FormEvent) {
    e.preventDefault()
    const missing = picked.find(f => drafts[factKey(f)].verdict === 'wrong' && !drafts[factKey(f)].says.trim())
    if (missing) {
      setError(`Tell us what ${missing.label.toLowerCase()} is now, or untick "This is wrong".`)
      return
    }
    const answers: Answer[] = picked.map(f => {
      const d = drafts[factKey(f)]
      return d.verdict === 'right'
        ? { field: f.field, session_id: f.session_id, verdict: 'right' }
        : { field: f.field, session_id: f.session_id, verdict: 'wrong', says: d.says.trim(), basis: d.basis || null, evidence_url: d.link.trim() || null }
    })
    setBusy(true)
    setError('')
    try {
      const typed = proven ? null : email.trim() || null
      await sendChecks(campId, answers, typed, token)
      const reports = answers.filter(a => a.verdict === 'wrong').length
      track('parent_check_sent', { camp_id: campId, right: answers.length - reports, wrong: reports })
      setSent({ emailed: !!typed, reports })
      setDrafts({})
    } catch (err) {
      setError((err as Error).message)
    } finally {
      setBusy(false)
    }
  }

  const row = (fact: FactCheck) => {
    const key = factKey(fact)
    const draft = drafts[key]
    const listed = fact.value != null
    return (
      <li key={key} className="space-y-2 py-3">
        <div className="flex justify-between gap-4">
          <span className="text-muted">{fact.label}</span>
          <span className="min-w-0 break-words text-right text-ink">
            {isLink(fact)
              ? <TextLink href={fact.value as string} external className="break-all">Open the link</TextLink>
              : factValue(fact)}
          </span>
        </div>
        {factNote(fact) && <Text variant="caption" tone="muted">{factNote(fact)}</Text>}
        <fieldset className="flex flex-wrap gap-2">
          <legend className="sr-only">{fact.session_name ? `${fact.session_name}: ` : ''}{fact.label}</legend>
          {listed && (
            <ChoiceChip checked={draft?.verdict === 'right'} onChange={() => pick(fact, 'right')}>Still right</ChoiceChip>
          )}
          <ChoiceChip checked={draft?.verdict === 'wrong'} onChange={() => pick(fact, 'wrong')}>
            {listed ? 'This is wrong' : 'I know this'}
          </ChoiceChip>
        </fieldset>
        {draft?.verdict === 'wrong' && (
          <div className="space-y-3 pb-1 pt-1">
            <Field label="What is it now?" hint={`${draft.says.length} of ${SAYS_MAX} characters`}>
              {id => (
                <Textarea id={id} rows={2} maxLength={SAYS_MAX} value={draft.says}
                  onChange={e => edit(fact, { says: e.target.value })} />
              )}
            </Field>
            <Field label="How do you know?" optional>
              {id => (
                <Select id={id} fieldSize="sm" value={draft.basis} onChange={e => edit(fact, { basis: e.target.value as Basis | '' })}>
                  <option value="">Choose one</option>
                  {BASIS.map(b => <option key={b.value} value={b.value}>{b.label}</option>)}
                </Select>
              )}
            </Field>
            <Field label="A link that shows it" optional>
              {id => (
                <Input id={id} fieldSize="sm" type="url" inputMode="url" placeholder="https://" value={draft.link}
                  onChange={e => edit(fact, { link: e.target.value })} />
              )}
            </Field>
          </div>
        )}
      </li>
    )
  }

  return (
    <section>
      {/* What parents told us, apart from the trust mark and in muted text: it is their word, no stronger. */}
      {noted.length > 0 && (
        <div className="mb-6">
          <h2 className="mb-2 text-small font-semibold text-ink">From parents</h2>
          <ul className="space-y-1.5 text-muted">
            {noted.map(f => (
              <li key={factKey(f)}>
                <span className="text-ink">{f.session_name ? `${f.session_name}, ${f.label.toLowerCase()}` : f.label}:</span>{' '}
                {factNote(f)}
              </li>
            ))}
          </ul>
        </div>
      )}
      <h2 className="mb-1 text-small font-semibold text-ink">Know this camp?</h2>
      <Button variant="link" className="whitespace-normal text-left" aria-expanded={open} aria-controls={panel}
        onClick={() => { setOpen(o => !o); setSent(null); if (!open) track('parent_check_opened', { camp_id: campId }) }}>
        Tell us what&rsquo;s right and what&rsquo;s wrong
      </Button>

      {open && (
        <div id={panel} className="mt-4 space-y-4">
          {sent ? (
            <Notice tone="success" aria-live="polite">
              {sent.emailed
                ? <>Check your email for a link to confirm. Your answers count once you press Confirm on that page.</>
                : <>Thanks. Your answers about {campName} are in.</>}
              {sent.reports > 0 && <> A person checks every report against the camp&rsquo;s own page within two working days. Nothing on this page changes until they have.</>}
            </Notice>
          ) : !facts ? (
            error ? <Notice tone="error">{error}</Notice> : <Text variant="small" tone="muted">Loading…</Text>
          ) : (
            <form onSubmit={send} className="space-y-4">
              <Text variant="small" tone="muted">
                Answer only what you know. A report goes to a person, who checks the camp&rsquo;s own page.
              </Text>
              <ul className="divide-y divide-line border-y border-line">{groups.camp.map(row)}</ul>
              {groups.sessions.map((g, i) => (
                <div key={i}>
                  <h3 className="mb-1 font-semibold text-ink">{g.name}</h3>
                  <ul className="divide-y divide-line border-y border-line">{g.facts.map(row)}</ul>
                </div>
              ))}

              {picked.length > 0 && !proven && (
                <Field
                  label={anyRight ? 'Your email' : 'Want to hear what we find?'}
                  optional={!anyRight}
                  hint="So one parent counts once, and so we can tell you what we found. We never show your address or share it with the camp."
                >
                  {id => (
                    <Input id={id} type="email" required={anyRight} autoComplete="email" placeholder="you@example.com"
                      value={email} onChange={e => setEmail(e.target.value)} />
                  )}
                </Field>
              )}
              {anyRight && !proven && (
                <Text variant="caption" tone="muted">
                  We email one link. &ldquo;Still right&rdquo; counts once you press Confirm on that page.
                </Text>
              )}
              {error && <p role="alert" className="text-small text-error">{error}</p>}
              <Button type="submit" size="lg" block disabled={busy || picked.length === 0}>
                {busy ? 'Sending…' : picked.length > 1 ? `Send ${picked.length} answers` : 'Send'}
              </Button>
            </form>
          )}
        </div>
      )}
    </section>
  )
}
