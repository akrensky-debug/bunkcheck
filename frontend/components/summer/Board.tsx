'use client'

import { useState } from 'react'
import type { Board, Cell, KidRow, Option, Pick } from '@/lib/summer'
import type { Week } from '@/lib/summer'
import { TONE_WORD, cellTone, fmtDay, money, toneCounts, weekName } from '@/lib/summer'
import {
  Button, ChoiceChip, Heading, Meta, StatusCounts, StatusDot, StatusMark, StatusStrip, Text, TextLink, cx,
  statusEdge,
} from '@/components/ui'
import { miles } from '@/lib/format'

/** Before we know the dates: one line per kid, nothing to fill in yet. */
export function KidLines({ kids, year }: { kids: Array<{ name: string; age: number | null }>; year: number }) {
  if (!kids.length) return null
  return (
    <ul className="divide-y divide-line border-y border-line">
      {kids.map(k => (
        <li key={k.name} className="py-3">
          <Text><span className="font-semibold">{k.name}</span>{k.age != null && `, ${k.age}`}: summer {year}</Text>
        </li>
      ))}
    </ul>
  )
}

export function SummerBoard({ board, busy, home = null, overnight = false, onAdd, onChoose, onRemove, onAway, onEditTrip }: {
  board: Board
  busy: boolean
  /** The family's town, so "Browse all camps" searches there instead of an empty search. */
  home?: string | null
  /** The family said overnight camp is an option: link to overnight camps for kids old enough. */
  overnight?: boolean
  onAdd: (kid: string, week: string, o: Option, choose: boolean) => void
  onChoose: (p: Pick) => void
  onRemove: (p: Pick) => void
  /** Mark a week away for the whole family. */
  onAway: (w: Week) => void
  /** Open the trip that covers this kid's week. */
  onEditTrip: (kid: string, w: Week) => void
}) {
  const [kidIndex, setKidIndex] = useState(0)
  const [openCell, setOpenCell] = useState<string | null>(null)
  const kid = board.kids[Math.min(kidIndex, board.kids.length - 1)]
  const weeks = new Map(board.weeks.map(w => [w.week_of, w]))  // short weeks are named by their days
  const props = { weeks, busy, home, openCell, setOpenCell, onAdd, onChoose, onRemove, onAway, onEditTrip }
  // The header counts in the strip's own words: weeks set, and weeks in progress (picked, not booked).
  const counts = board.kids.map(toneCounts)
  const set = counts.reduce((n, c) => n + c.go, 0)
  const inProgress = counts.reduce((n, c) => n + c.caution, 0)
  const overnightKids = overnight ? board.kids.filter(k => (k.age ?? 0) >= OVERNIGHT_MIN_AGE) : []

  return (
    <section className="space-y-6" aria-label="Your summer board">
      <div className="flex flex-wrap items-baseline justify-between gap-x-6 gap-y-1">
        <Heading level="h2">{set} of {board.weeks_needed} weeks set</Heading>
        {/* The total is a reference line at the bottom; each picked week shows its own cost. */}
        {inProgress > 0 && <Text tone="muted">{inProgress} in progress</Text>}
      </div>
      {/* The next step is a place to go, not a sentence to read. No legend: every count and
          every week already says set, in progress or open in words. */}
      {board.start_with && (
        <Text tone="muted">
          Start with{' '}
          <TextLink href={`#${kidAnchor(kid, { week_of: board.start_with } as Cell)}`} arrow className="lg:hidden">
            the week of {fmtDay(board.start_with)}
          </TextLink>
          <TextLink href={`#week-${board.start_with}`} arrow className="hidden lg:inline-flex">
            the week of {fmtDay(board.start_with)}
          </TextLink>
        </Text>
      )}
      {overnightKids.length > 0 && (
        <div className="flex flex-wrap gap-x-6 gap-y-1">
          {overnightKids.map(k => (
            <TextLink key={k.name} href={overnightSearch(k.age, home)} arrow className="text-small">
              Overnight camps for {k.name}
            </TextLink>
          ))}
        </div>
      )}

      {/* Phones: one kid at a time, weeks down the page. */}
      <div className="space-y-4 lg:hidden">
        {board.kids.length > 1 && (
          <div className="flex flex-wrap gap-2" role="radiogroup" aria-label="Whose summer">
            {board.kids.map((k, i) => (
              <ChoiceChip key={k.name} type="radio" name="kid" checked={i === kidIndex} onChange={() => setKidIndex(i)}>
                {k.name}: {toneCounts(k).go} of {k.weeks_needed}
              </ChoiceChip>
            ))}
          </div>
        )}
        <KidStatus kid={kid} byWeek={weeks} anchor={c => c.state === 'not_needed' ? undefined : `#${kidAnchor(kid, c)}`} />
        <ul className="divide-y divide-line border-y border-line">
          {kid.cells.filter(c => c.state !== 'not_needed').map(c => (
            <li key={c.week_of} id={kidAnchor(kid, c)} className="scroll-mt-20 py-4">
              <WeekCell kid={kid} cell={c} showWeek {...props} />
            </li>
          ))}
        </ul>
      </div>

      {/* Wide screens: a row per week, a column per kid, like the spreadsheet. */}
      <div className="hidden space-y-8 lg:block">
        <div className="max-w-narrow space-y-5">
          {board.kids.map(k => (
            <KidStatus key={k.name} kid={k} byWeek={weeks} named={board.kids.length > 1} anchor={c => `#week-${c.week_of}`} />
          ))}
        </div>
        <table className="w-full table-fixed border-collapse">
          <thead>
            <tr className="border-b border-line">
              <th scope="col" className="w-28 py-2 pr-4 text-left text-small font-semibold text-muted">Week of</th>
              {board.kids.map(k => (
                <th key={k.name} scope="col" className="py-2 pr-4 text-left text-small font-semibold text-ink">
                  {k.name} <span className="font-normal text-muted">{toneCounts(k).go} of {k.weeks_needed} set</span>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {board.weeks.map((w, wi) => (
              <tr key={w.week_of} id={`week-${w.week_of}`} className="scroll-mt-20 border-b border-line align-top">
                <th scope="row" className="py-4 pr-4 text-left text-small font-semibold text-ink">{weekName(w, w.week_of, true)}</th>
                {board.kids.map(k => (
                  <td key={k.name} className="py-4 pr-4">
                    <WeekCell kid={k} cell={k.cells[wi]} {...props} />
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {board.cost > 0 && (
        <Text variant="small" tone="muted">
          The camps you&rsquo;ve picked add up to <span className="tabular-nums">{money(board.cost)}</span> at listed prices.
        </Text>
      )}
      {board.notes.map(n => <Text key={n} variant="small" tone="muted">{n}</Text>)}
    </section>
  )
}

const STATE_LINE: Partial<Record<Cell['state'], string>> = {
  registered: 'Registered', waitlisted: 'Waitlisted', chosen: 'Picked', covered: 'On your calendar', away: 'Away',
}

/** ", week 2 of 2" on each week of a chosen session that runs more than a week. */
const sessionPart = (c: Cell) =>
  c.session_week && c.session_weeks ? `, week ${c.session_week} of ${c.session_weeks}` : ''

// Overnight camps take kids from about 7 (summer_brief.OVERNIGHT_MIN_AGE: the median youngest age
// across our overnight listings).
const OVERNIGHT_MIN_AGE = 7

function overnightSearch(age: number | null, home?: string | null) {
  const q = new URLSearchParams({ camp_type: 'sleepaway' })
  if (age != null) q.set('age', String(age))
  if (home) q.set('location', home)
  return `/search?${q}`
}

const kidAnchor = (kid: KidRow, c: Cell) => `week-${kid.name.toLowerCase().replace(/[^a-z0-9]+/g, '-')}-${c.week_of}`

/** How a week reads to a screen reader on the strip: "Week of Jun 29: open, nothing yet". */
function weekWord(c: Cell, w?: Week) {
  const state = {
    registered: 'registered', covered: 'on your calendar', away: 'away', chosen: 'picked', waitlisted: 'waitlisted',
    ideas: `${c.picks.length} idea${c.picks.length === 1 ? '' : 's'}`, open: 'open, nothing yet', not_needed: 'no camp needed',
  }[c.state]
  const hours = c.hours === 'short' ? ', hours short' : c.hours === 'check' ? ', confirm hours' : ''
  return `${weekName(w, c.week_of)}: ${state}${sessionPart(c)}${c.label && c.state !== 'away' ? ` (${c.label})` : ''}${hours}`
}

/** One kid's summer at a glance: counts by tone and a strip with a segment per week. */
function KidStatus({ kid, byWeek, named, anchor }: {
  kid: KidRow; byWeek: Map<string, Week>; named?: boolean; anchor: (c: Cell) => string | undefined
}) {
  const n = toneCounts(kid)
  const weeks = (k: number) => `${k} week${k === 1 ? '' : 's'}`
  return (
    <div className="space-y-2">
      <div className="flex flex-wrap items-baseline gap-x-4 gap-y-1">
        {named && <Text as="span" className="w-24 font-semibold">{kid.name}</Text>}
        <StatusCounts items={[
          { tone: 'go', count: n.go, label: `${n.go === 1 ? 'week' : 'weeks'} ${TONE_WORD.go}` },
          { tone: 'caution', count: n.caution, label: TONE_WORD.caution },
          { tone: 'needs', count: n.needs, label: TONE_WORD.needs },
        ]} />
        {n.go + n.caution + n.needs === 0 && <Text as="span" variant="small" tone="muted">No camp needed yet</Text>}
      </div>
      <StatusStrip
        label={`${kid.name}'s summer, ${weeks(kid.cells.length)}`}
        segments={kid.cells.map(c => ({ key: c.week_of, tone: cellTone(c), label: weekWord(c, byWeek.get(c.week_of)), href: anchor(c) }))}
      />
    </div>
  )
}

// A week opens on its three nearest camps; the rest are one tap away, so a week never fills two screens.
const FIRST_OPTIONS = 3

function WeekCell({ kid, cell, weeks, showWeek, busy, home, openCell, setOpenCell, onAdd, onChoose, onRemove, onAway, onEditTrip }: {
  kid: KidRow
  cell: Cell
  weeks: Map<string, Week>
  showWeek?: boolean
  busy: boolean
  home: string | null
  openCell: string | null
  setOpenCell: (k: string | null) => void
  onAdd: (kid: string, week: string, o: Option, choose: boolean) => void
  onChoose: (p: Pick) => void
  onRemove: (p: Pick) => void
  onAway: (w: Week) => void
  onEditTrip: (kid: string, w: Week) => void
}) {
  const key = `${kid.name}|${cell.week_of}`
  const open = openCell === key
  const [allOptions, setAllOptions] = useState(false)
  // Camps not already on this week's list, nearest first (no distance last), then cheapest.
  const options = cell.options
    .filter(o => !cell.picks.some(p => p.camp_id === o.camp_id))
    .sort((a, b) => (a.distance_miles ?? Infinity) - (b.distance_miles ?? Infinity)
      || (a.price_per_week ?? Infinity) - (b.price_per_week ?? Infinity))
  const shown = allOptions ? options : options.slice(0, FIRST_OPTIONS)
  const browse = `/search?${new URLSearchParams({ ...(home ? { location: home } : {}), ...(kid.age != null ? { age: String(kid.age) } : {}) })}`
  const tone = cellTone(cell)
  const week = weeks.get(cell.week_of)
  if (cell.state === 'not_needed') return (
    <div className={cx('pl-3', statusEdge(tone))}>
      {showWeek && <Text variant="small" tone="muted">{weekName(weeks.get(cell.week_of), cell.week_of)}</Text>}
      <Text variant="small" tone="muted" className="inline-flex items-center gap-2"><StatusDot tone={tone} />No camp needed</Text>
    </div>
  )

  const planned = ['registered', 'chosen', 'covered', 'away'].includes(cell.state)
  const ideas = cell.picks.filter(p => p.state !== 'chosen')
  // The picked camp's own cost, as booked: '$350/week', or '$1,375 for 2 weeks'. A longer session
  // shows it once, on its first week on this board (which can be its second week, when it starts
  // before the summer does), so it never looks paid twice.
  const chosen = cell.picks.find(p => p.state === 'chosen')
  const firstWeek = chosen && kid.cells.find(c => c.picks.some(p => p.id === chosen.id && p.state === 'chosen'))
  const cost = chosen?.price_label && firstWeek?.week_of === cell.week_of ? chosen : null
  return (
    <div className={cx('space-y-2 pl-3', statusEdge(tone))}>
      <div className="flex flex-wrap items-baseline justify-between gap-x-3">
        <div className="min-w-0">
          {showWeek && <Text variant="small" tone="muted">{weekName(weeks.get(cell.week_of), cell.week_of)}</Text>}
          <div className="flex items-start gap-2">
            <StatusDot tone={tone} className="mt-1.5" />
            {planned ? (
              <Text className="font-semibold">
                {cell.label ?? STATE_LINE[cell.state]}
                {cell.label !== STATE_LINE[cell.state] && <span className="font-normal text-muted"> · {STATE_LINE[cell.state]}{sessionPart(cell)}</span>}
              </Text>
            ) : cell.state === 'waitlisted' ? (
              <Text className="font-semibold">
                {cell.label}<span className="font-normal text-muted"> · Waitlisted</span>
              </Text>
            ) : (
              <Text tone={ideas.length ? 'ink' : 'muted'}>{ideas.length ? `${ideas.length} idea${ideas.length === 1 ? '' : 's'}` : 'Nothing yet'}</Text>
            )}
          </div>
          {cost && (
            <Text className="pl-4 tabular-nums">
              {cost.price_label}
              {cost.last_season && <span className="text-muted"> · last summer&rsquo;s price</span>}
            </Text>
          )}
        </div>
        <div className="flex flex-wrap gap-x-4">
          {cell.state !== 'away' && cell.state !== 'registered' && (
            <Button variant="link" size="sm" onClick={() => setOpenCell(open ? null : key)} aria-expanded={open}>
              {open ? 'Close' : planned ? 'Change' : 'Plan this week'}
            </Button>
          )}
          {week && (cell.state === 'open' || cell.state === 'ideas') && (
            <Button variant="link" size="sm" disabled={busy} onClick={() => onAway(week)}>We&rsquo;re away</Button>
          )}
          {week && cell.state === 'away' && (
            <Button variant="link" size="sm" disabled={busy} onClick={() => onEditTrip(kid.name, week)}>Edit</Button>
          )}
        </div>
      </div>
      {cell.hours === 'short' && <p><StatusMark tone="caution" weight="regular">{cell.hours_note ?? 'Doesn’t cover your hours'}</StatusMark></p>}
      {cell.hours === 'check' && <p><StatusMark tone="caution" weight="regular">{cell.hours_note ?? 'Confirm the hours with the camp'}</StatusMark></p>}

      {open && (
        <div className="space-y-4 pt-2">
          {cell.picks.length > 0 && (
            <ul className="space-y-3">
              {cell.picks.map(p => (
                <li key={p.id} className="space-y-1">
                  <Text variant="small" className="font-semibold">
                    <TextLink href={`/camps/${p.camp_id}`}>{p.name}</TextLink>
                  </Text>
                  <Meta parts={[
                    p.city,
                    p.price_label,
                    p.last_season ? `${seasonOf(p.start_date)} price, for reference` : null,
                  ]} />
                  <div className="flex gap-4">
                    {p.state !== 'chosen' && <Button variant="link" size="sm" disabled={busy} onClick={() => onChoose(p)}>Pick this one</Button>}
                    <Button variant="danger" size="sm" disabled={busy} onClick={() => onRemove(p)}>Remove</Button>
                  </div>
                </li>
              ))}
            </ul>
          )}
          {options.length > 0 ? (
            <div className="space-y-2">
              <Text variant="small" tone="muted">
                {cell.picks.length ? 'More' : options.length} camp{options.length === 1 ? '' : 's'} near you this week, nearest first
              </Text>
              <ul className="space-y-3">
                {shown.map(o => (
                  <li key={o.camp_id} className="space-y-1">
                    <Text variant="small" className="font-semibold"><TextLink href={`/camps/${o.camp_id}`}>{o.name}</TextLink></Text>
                    <Meta parts={[
                      o.city,
                      miles(o.distance_miles),
                      o.price_label,
                      o.extended_care ? 'extended care' : null,
                      o.last_season ? `${seasonOf(o.start_date)} dates, for reference` : null,
                    ]} />
                    <div className="flex gap-4">
                      <Button variant="link" size="sm" disabled={busy} onClick={() => onAdd(kid.name, cell.week_of, o, false)}>Add idea</Button>
                      <Button variant="link" size="sm" disabled={busy} onClick={() => onAdd(kid.name, cell.week_of, o, true)}>Pick this one</Button>
                    </div>
                  </li>
                ))}
              </ul>
              {options.length > shown.length && (
                <Button variant="link" size="sm" onClick={() => setAllOptions(true)}>
                  Show {options.length - shown.length} more
                </Button>
              )}
            </div>
          ) : !cell.picks.length && (
            <Text variant="small" tone="muted">No camps near you have posted this week yet.</Text>
          )}
          <TextLink href={browse} arrow className="text-small">Browse all camps{home ? ` near ${home.split(',')[0]}` : ''}</TextLink>
        </div>
      )}
    </div>
  )
}

/** The year a last-season date or price is from, for "2026 price, for reference". */
function seasonOf(day: string | null | undefined): string {
  return day && /^\d{4}/.test(day) ? day.slice(0, 4) : 'Last year\u2019s'
}
