'use client'

import { rememberTown } from '@/lib/town'
import { useEffect, useId, useRef, useState } from 'react'
import { nearestPlace, placeSuggestions } from '@/lib/api'
import { MAX_KIDS, firstLook, type FirstLook } from '@/lib/first-look'
import { answerBrief } from '@/lib/summer'
import { track } from '@/lib/analytics'
import type { Family } from '@/lib/agent'
import { SummerWeeks } from '@/components/home/SummerWeeks'
import { Button, ChoiceChip, Heading, Input, Text, TextLink } from '@/components/ui'

const AGES = [3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14]
const short = (town: string) => town.replace(/, [A-Z]{2}$/, '')

const called = (ages: number[]) => ages.map(a => `Your ${a}-year-old`)

/**
 * The first thing a new parent sees: a summer, week by week, with real camps in it. It opens on
 * Providence. A town swaps in the camps near them, then ages narrow it to camps that take each kid.
 * Both are saved to the guest family, so the planner and the assistant start from them.
 */
export default function FirstPlan({ near, family, example, onPlan }: {
  near: { lat: number; lng: number } | null
  family: Family | null
  example: FirstLook | null
  /** Called once the weeks on screen are the parent's own, not the example. */
  onPlan: () => void
}) {
  const [draft, setDraft] = useState('')
  const [guessed, setGuessed] = useState(false)
  const [towns, setTowns] = useState<string[]>([])
  const [town, setTown] = useState<string | null>(null)
  const [ages, setAges] = useState<number[]>([])
  const [look, setLook] = useState<FirstLook | null>(null)
  const [missing, setMissing] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const touched = useRef(false)
  const townList = useId()

  const kids = (family?.profile.kids ?? []).filter(k => typeof k.age === 'number').slice(0, MAX_KIDS)
  const named = kids.length > 0 && kids.every(k => k.name)

  useEffect(() => { track('first_visit_shown', { had_location: !!near }) }, [])  // eslint-disable-line react-hooks/exhaustive-deps

  // Put the nearest town in the box from the visitor's rough location. They still press the button.
  useEffect(() => {
    if (!near) return
    nearestPlace(near.lat, near.lng)
      .then(t => { if (!touched.current) { setDraft(t); setGuessed(true) } })
      .catch(() => { /* they type it */ })
  }, [near])  // eslint-disable-line react-hooks/exhaustive-deps

  // A family that already told us its town starts on its own weeks.
  const home = family?.profile.home_location
  const familyId = family?.id
  useEffect(() => {
    if (!home || touched.current) return
    touched.current = true
    setDraft(home)
    setGuessed(false)
    setAges(kids.map(k => k.age as number))
    setTown(home)
  }, [familyId, home])  // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    if (!town) return
    let live = true
    setBusy(true)
    setError('')
    firstLook(town, ages).then(l => {
      if (!live) return
      if (!l.location_found) { setMissing(town); return }
      setMissing(null)
      setLook(l)
      rememberTown(l.location)
      onPlan()
      if (l.location !== home) save({ home_location: l.location })
    }).catch(() => live && setError('We couldn\u2019t load the camps. Try again in a minute.')).finally(() => live && setBusy(false))
    return () => { live = false }
  }, [town, ages])  // eslint-disable-line react-hooks/exhaustive-deps

  // Someone quick can pick a town before their guest family has loaded. Save it when it does.
  useEffect(() => {
    if (!family || home || !look) return
    save({ home_location: look.location, ...(ages.length ? { kids: ages.map(age => ({ age })) } : {}) })
  }, [familyId])  // eslint-disable-line react-hooks/exhaustive-deps

  const save = (update: Parameters<typeof answerBrief>[1]) => {
    if (family) answerBrief(family.id, update).catch(() => { /* the weeks still show; the planner asks again */ })
  }

  function type(v: string) {
    touched.current = true
    setGuessed(false)
    setDraft(v)
    placeSuggestions(v).then(setTowns)
  }

  function submit(e: React.FormEvent) {
    e.preventDefault()
    const t = draft.trim()
    if (!t) return
    touched.current = true
    setTown(t)
    track('first_visit_answer', { field: 'town' })
  }

  function toggleAge(a: number) {
    const next = ages.includes(a) ? ages.filter(x => x !== a) : [...ages, a].sort((x, y) => x - y)
    if (next.length > MAX_KIDS) return
    setAges(next)
    track('first_visit_answer', { field: 'ages', count: next.length })
    // Names come later, in the planner. An age is enough to know which camps will take a kid.
    save({ kids: next.map(age => ({ age })) })
  }

  const shown = look ?? example
  const labels = !look ? [] : named ? kids.map(k => k.name as string) : called(ages)

  return (
    <section aria-labelledby="weeks" className="rounded-lg border border-line bg-surface p-4 shadow-soft sm:p-6">
      <form onSubmit={submit}>
        <label htmlFor="first-town" className="font-semibold text-ink">Where do you live?</label>
        <div className="mt-2 flex gap-2">
          <Input id="first-town" value={draft} onChange={e => type(e.target.value)} onFocus={e => e.target.select()}
            placeholder="Your town" autoComplete="address-level2" list={townList} maxLength={80} className="min-w-0 flex-1" />
          <Button type="submit" disabled={!draft.trim() || busy} className="h-auto shrink-0">{busy ? 'Looking' : 'Show camps'}</Button>
        </div>
        <datalist id={townList}>{towns.map(t => <option key={t} value={t} />)}</datalist>
        {guessed && !look && <Text variant="small" tone="muted" className="mt-1">A guess from your internet connection. We don&rsquo;t keep it.</Text>}
      </form>

      <div aria-live="polite">
        {missing && <Text className="mt-4">We don&rsquo;t have camps near {missing} yet. Try the next town over.</Text>}
        {error && <Text tone="error" className="mt-4">{error}</Text>}
      </div>

      {look && !named && (
        <fieldset className="mt-6">
          <legend className="font-semibold text-ink">How old are your kids?</legend>
          <div className="mt-2 flex flex-wrap gap-2">
            {AGES.map(a => <ChoiceChip key={a} checked={ages.includes(a)} onChange={() => toggleAge(a)}>{a}</ChoiceChip>)}
          </div>
        </fieldset>
      )}

      {shown && (
        <div className="mt-6">
          <Heading level="h2" id="weeks">
            {look ? `Summer ${look.season} near ${short(look.location)}` : `Here\u2019s summer ${shown.season} near Providence`}
          </Heading>
          <Text variant="small" tone="muted" className="mb-2 mt-1">
            {look
              ? `We picked one camp a week, out of ${look.camps_nearby} nearby. Check with the camp that there\u2019s still room.`
              : 'Real camps near Providence, one a week. Put in your town, then your kids\u2019 ages, to see yours.'}
          </Text>
          <SummerWeeks look={shown} kids={labels} busy={busy} />
          {look && (
            <div className="mt-6 flex flex-wrap items-center gap-x-6 gap-y-3">
              <Button href="/summer" size="lg">Plan your summer</Button>
              <TextLink href={`/search?location=${encodeURIComponent(look.location)}${ages.length === 1 ? `&age=${ages[0]}` : ''}`}>
                Every camp near {short(look.location)}
              </TextLink>
            </div>
          )}
        </div>
      )}
    </section>
  )
}
