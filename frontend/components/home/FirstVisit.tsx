'use client'

import { useEffect, useMemo, useState } from 'react'
import { nearestPlace, searchCamps, type CampSearchResult } from '@/lib/api'
import { answerBrief } from '@/lib/summer'
import { track } from '@/lib/analytics'
import type { Family } from '@/lib/agent'
import HeartButton from '@/components/HeartButton'
import { Button, ChoiceChip, Heading, Input, List, Meta, Text, TextLink } from '@/components/ui'

const AGES = [3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14]
const BUDGETS: Array<{ label: string; max: number | null }> = [
  { label: 'Under $300', max: 300 }, { label: 'Under $450', max: 450 }, { label: 'Any price', max: null },
]
const SHOW = 5

type Ranked = CampSearchResult & { fits: number }

/**
 * The first thing a new parent sees: real camps near their town, before any question. Then one
 * tap at a time (ages, then a weekly budget), each re-sorting the camps on screen and saved to the
 * guest family, so the summer planner and the assistant start from it. The town comes from the
 * visitor's rough location (app/page.tsx) or the family; one tap changes it.
 */
export default function FirstVisit({ near, family }: { near: { lat: number; lng: number } | null; family: Family | null }) {
  const saved = family?.profile
  const named = (saved?.kids ?? []).filter(k => k.name)
  const [town, setTown] = useState<string | null>(saved?.home_location || null)
  const [editing, setEditing] = useState(false)
  const [from, setFrom] = useState<'family' | 'location' | 'typed' | null>(saved?.home_location ? 'family' : null)

  // No town yet: the nearest one we know to the visitor's rough location, or ask.
  useEffect(() => {
    if (town || saved?.home_location) return
    if (!near) { setEditing(true); return }
    nearestPlace(near.lat, near.lng)
      .then(t => { setTown(t); setFrom('location') })
      .catch(() => setEditing(true))
  }, [near])  // eslint-disable-line react-hooks/exhaustive-deps
  const [draft, setDraft] = useState('')
  const [ages, setAges] = useState<number[]>([])
  const [budget, setBudget] = useState<number | null | undefined>(undefined)
  const [camps, setCamps] = useState<Ranked[] | null>(null)
  const [found, setFound] = useState(true)
  const [busy, setBusy] = useState(false)

  // A family that already told us things starts from them.
  useEffect(() => {
    if (!family) return
    if (family.profile.home_location) { setTown(family.profile.home_location); setEditing(false); setFrom('family') }
    const known = (family.profile.kids ?? []).map(k => k.age).filter((a): a is number => typeof a === 'number')
    if (known.length) setAges(known)
    if (typeof family.profile.weekly_budget === 'number') setBudget(family.profile.weekly_budget)
  }, [family])

  useEffect(() => { track('first_visit_shown', { had_location: !!near }) }, [])  // eslint-disable-line react-hooks/exhaustive-deps

  // Search once per age and put camps that fit every kid first.
  useEffect(() => {
    if (!town) return
    let live = true
    setBusy(true)
    const max = budget ?? undefined
    const runs = (ages.length ? ages : [undefined]).map(age =>
      searchCamps({ location: town, age, max_price_per_week: max, limit: 20, sort: 'best_match' }))
    Promise.all(runs).then(results => {
      if (!live) return
      setFound(results[0]?.location_found !== false)
      const byId = new Map<string, Ranked>()
      results.forEach(r => r.results.forEach(c => {
        const had = byId.get(c.id)
        byId.set(c.id, had ? { ...had, fits: had.fits + 1 } : { ...c, fits: 1 })
      }))
      setCamps(Array.from(byId.values()).sort((a, b) => b.fits - a.fits))
    }).catch(() => live && setCamps([])).finally(() => live && setBusy(false))
    return () => { live = false }
  }, [town, ages, budget])

  const save = (update: Parameters<typeof answerBrief>[1]) => {
    if (family) answerBrief(family.id, update).catch(() => { /* the camps still show; the planner asks again */ })
  }

  function toggleAge(a: number) {
    const next = ages.includes(a) ? ages.filter(x => x !== a) : [...ages, a].sort((x, y) => x - y)
    setAges(next)
    track('first_visit_answer', { field: 'ages', count: next.length })
    // Names come later, in the planner or the chat; an age alone is enough to rank camps.
    if (!named.length) save({ kids: next.map(age => ({ age })) })
  }

  function chooseBudget(max: number | null) {
    setBudget(max)
    track('first_visit_answer', { field: 'budget', max })
    if (max) save({ weekly_budget: max })
  }

  function setPlace(e: React.FormEvent) {
    e.preventDefault()
    const t = draft.trim()
    if (!t) return
    setTown(t)
    setFrom('typed')
    setEditing(false)
    track('first_visit_answer', { field: 'town' })
    save({ home_location: t })
  }

  const kidsLine = useMemo(() => named.length
    ? named.map(k => `${k.name}${k.age ? `, ${k.age}` : ''}`).join(' and ')
    : null, [named])
  const fitsAll = ages.length > 1 && camps ? camps.filter(c => c.fits === ages.length).length : null

  return (
    <section aria-labelledby="near-you" className="mt-10 space-y-6">
      <div className="space-y-1">
        <Heading level="h2" id="near-you">
          {town ? <>Summer camps near {town.replace(/, [A-Z]{2}$/, '')}</> : editing ? 'Where do you live?' : 'Finding camps near you…'}
        </Heading>
        {from === 'location' && !editing && <Text variant="small" tone="muted">From your rough location. We don&rsquo;t store it.</Text>}
        {!editing && town && (
          <button type="button" onClick={() => { setDraft(''); setEditing(true) }}
            className="text-small text-muted underline decoration-line underline-offset-4 hover:text-ink">
            Not your town? Change it
          </button>
        )}
      </div>

      {editing && (
        <form onSubmit={setPlace} className="flex max-w-narrow gap-2">
          <Input id="first-town" value={draft} onChange={e => setDraft(e.target.value)} placeholder="Town, like Cranston"
            aria-label="Your town" autoComplete="address-level2" className="flex-1" />
          <Button type="submit" disabled={!draft.trim()}>Show camps</Button>
        </form>
      )}

      {town && (
        <>
          <div className="space-y-2">
            <p className="font-semibold text-ink">{kidsLine ? `For ${kidsLine}` : 'How old are they? Tap each kid’s age.'}</p>
            {!kidsLine && (
              <div className="flex flex-wrap gap-2" role="group" aria-label="Kids' ages">
                {AGES.map(a => (
                  <ChoiceChip key={a} checked={ages.includes(a)} onChange={() => toggleAge(a)}>{a}</ChoiceChip>
                ))}
              </div>
            )}
          </div>

          {ages.length > 0 && (
            <div className="space-y-2">
              <p className="font-semibold text-ink">About how much a week, per kid?</p>
              <div className="flex flex-wrap gap-2" role="group" aria-label="Weekly budget">
                {BUDGETS.map(b => (
                  <ChoiceChip key={b.label} type="radio" name="first-budget" checked={budget === b.max} onChange={() => chooseBudget(b.max)}>{b.label}</ChoiceChip>
                ))}
              </div>
            </div>
          )}

          <div aria-live="polite">
            {!found ? (
              <Text tone="muted">We don&rsquo;t have camps around {town} yet. Try a nearby town.</Text>
            ) : camps === null ? (
              <Text tone="muted">Finding camps…</Text>
            ) : camps.length === 0 ? (
              <Text tone="muted">Nothing fits all of that nearby. Try another price or age.</Text>
            ) : (
              <>
                <Meta className="mb-1" parts={[
                  busy ? 'Updating…' : `${camps.length} ${camps.length === 1 ? 'camp' : 'camps'} nearby`,
                  fitsAll !== null && `${fitsAll} fit every kid`,
                ]} />
                <List>
                  {camps.slice(0, SHOW).map(c => (
                    <li key={c.id} className="flex items-center gap-2">
                      <a href={`/camps/${c.slug || c.id}`} className="block min-w-0 flex-1 rounded-md px-3 py-4 transition-colors duration-150 hover:bg-tint active:bg-tint">
                        <span className="block font-semibold text-ink">{c.name}</span>
                        <Meta parts={[
                          c.city,
                          c.age_min != null && c.age_max != null && `Ages ${c.age_min}–${c.age_max}`,
                          c.price_per_week ? `$${Math.round(c.price_per_week)} a week` : null,
                          ages.length > 1 && c.fits === ages.length && 'Fits every kid',
                        ]} />
                      </a>
                      <HeartButton campId={c.id} campName={c.name} />
                    </li>
                  ))}
                </List>
                <div className="mt-3 flex flex-wrap gap-x-6 gap-y-2 text-small">
                  <TextLink href={`/search?location=${encodeURIComponent(town)}${ages[0] ? `&age=${ages[0]}` : ''}`}>See all {camps.length}</TextLink>
                  <TextLink href="/summer">Plan every week of the summer</TextLink>
                </div>
              </>
            )}
          </div>
        </>
      )}
    </section>
  )
}
