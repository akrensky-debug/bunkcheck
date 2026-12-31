'use client'

import { useState } from 'react'
import { fmtDay, type AwayRange, type Board } from '@/lib/summer'
import { Button, ChoiceChip, Field, Input, Section, Stack, Text } from '@/components/ui'

const range = (t: AwayRange) => t.start_date === t.end_date ? fmtDay(t.start_date) : `${fmtDay(t.start_date)} to ${fmtDay(t.end_date)}`

/** Camps already picked or booked on days this trip covers: "Maya: Camp JORI". */
function clashes(t: AwayRange, board: Board): string[] {
  const out = new Set<string>()
  const weeks = new Map(board.weeks.map(w => [w.week_of, w]))
  for (const kid of board.kids) {
    if (t.child_name && t.child_name.toLowerCase() !== kid.name.toLowerCase()) continue
    for (const c of kid.cells) {
      const w = weeks.get(c.week_of)
      if (!w || !c.label || !['chosen', 'registered', 'waitlisted'].includes(c.state)) continue
      if (t.start_date <= w.last_day && t.end_date >= w.first_day) out.add(`${kid.name}: ${c.label}`)
    }
  }
  return Array.from(out)
}

/** Vacations and weeks with relatives: add, change or remove one. A week marked away on the board lands here too. */
export function Trips({ trips, board, busy, editing, onEdit, onSave }: {
  trips: AwayRange[]
  board: Board
  busy: boolean
  /** The trip whose form is open, 'new' for an empty one. */
  editing: number | 'new' | null
  onEdit: (which: number | 'new' | null) => void
  /** Saves the whole list. */
  onSave: (trips: AwayRange[]) => void
}) {
  const kids = board.kids.map(k => k.name)
  const save = (t: AwayRange) => {
    const next = editing === 'new' || editing === null ? [...trips, t] : trips.map((x, i) => (i === editing ? t : x))
    onSave(next.sort((a, b) => a.start_date.localeCompare(b.start_date)))
  }
  return (
    <Section id="trips" title="Trips and weeks away" level="h3" className="max-w-narrow scroll-mt-24 border-t border-line pt-6"
      action={editing === null && <Button variant="secondary" size="sm" onClick={() => onEdit('new')} disabled={busy}>Add a trip</Button>}>
      {!trips.length && editing === null && (
        <Text tone="muted">Vacation, or a week at Grandma&rsquo;s? Add it and we won&rsquo;t look for camp those days.</Text>
      )}
      <ul className="divide-y divide-line">
        {trips.map((t, i) => {
          if (editing === i) return (
            <li key={i} className="py-4">
              <TripForm trip={t} kids={kids} busy={busy} onSave={save} onCancel={() => onEdit(null)} />
            </li>
          )
          const both = clashes(t, board)
          return (
            <li key={i} className="flex flex-wrap items-baseline justify-between gap-x-6 gap-y-1 py-3">
              <div className="min-w-0">
                <Text className="font-semibold">{t.label}</Text>
                <Text variant="small" tone="muted">{range(t)}{kids.length > 1 && ` · ${t.child_name ?? 'Everyone'}`}</Text>
                {both.length > 0 && <Text variant="small">Same days as {both.join(' and ')}. Keep both, or change one.</Text>}
              </div>
              <div className="flex gap-4">
                <Button variant="link" size="sm" disabled={busy} aria-label={`Edit ${t.label}, ${range(t)}`} onClick={() => onEdit(i)}>Edit</Button>
                <Button variant="danger" size="sm" disabled={busy} aria-label={`Remove ${t.label}, ${range(t)}`}
                  onClick={() => onSave(trips.filter((_, j) => j !== i))}>Remove</Button>
              </div>
            </li>
          )
        })}
      </ul>
      {editing === 'new' && <TripForm kids={kids} busy={busy} onSave={save} onCancel={() => onEdit(null)} />}
    </Section>
  )
}

function TripForm({ trip, kids, busy, onSave, onCancel }: {
  trip?: AwayRange; kids: string[]; busy: boolean; onSave: (t: AwayRange) => void; onCancel: () => void
}) {
  const [label, setLabel] = useState(trip && trip.label !== 'Away' ? trip.label : '')
  const [start, setStart] = useState(trip?.start_date ?? '')
  const [end, setEnd] = useState(trip?.end_date ?? '')
  const [who, setWho] = useState<string | null>(trip?.child_name ?? null)
  const backwards = !!start && !!end && end < start
  return (
    <form className="space-y-4" onSubmit={e => {
      e.preventDefault()
      if (!start || !end || backwards) return
      onSave({ label: label.trim() || 'Away', start_date: start, end_date: end, child_name: who })
    }}>
      <Field label="What is it?" optional>
        {id => <Input id={id} value={label} maxLength={80} placeholder="Cape Cod, Grandma’s" onChange={e => setLabel(e.target.value)} />}
      </Field>
      <div className="grid grid-cols-2 gap-3">
        <Field label="First day">
          {id => <Input id={id} type="date" required value={start} onChange={e => { setStart(e.target.value); if (!end) setEnd(e.target.value) }} />}
        </Field>
        <Field label="Last day">
          {id => <Input id={id} type="date" required min={start || undefined} value={end} onChange={e => setEnd(e.target.value)} />}
        </Field>
      </div>
      {backwards && <Text variant="small" tone="error">The last day is before the first day. Which one should change?</Text>}
      {kids.length > 1 && (
        <fieldset>
          <legend className="mb-2 text-small font-semibold text-ink">Who&rsquo;s away?</legend>
          <div className="flex flex-wrap gap-2">
            <ChoiceChip type="radio" name="trip-who" checked={who === null} onChange={() => setWho(null)}>Everyone</ChoiceChip>
            {kids.map(k => (
              <ChoiceChip key={k} type="radio" name="trip-who" checked={who?.toLowerCase() === k.toLowerCase()} onChange={() => setWho(k)}>Just {k}</ChoiceChip>
            ))}
          </div>
        </fieldset>
      )}
      <Stack row gap={4} align="center" wrap>
        <Button type="submit" disabled={busy || !start || !end || backwards}>{trip ? 'Save changes' : 'Add trip'}</Button>
        <Button variant="link" onClick={onCancel}>Cancel</Button>
      </Stack>
    </form>
  )
}
