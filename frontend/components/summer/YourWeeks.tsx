'use client'

import { useEffect, useState } from 'react'
import { storedFamilyId } from '@/lib/agent'
import { cellTone, getBoard, type Board, type Cell } from '@/lib/summer'
import { NEEDS_FILL, StatusDot, TextLink, cx, type StatusTone } from '@/components/ui'

/**
 * A camp page in the context of the family's own summer: the same marks and words as the summer
 * board (set, in progress, open), so a week that needs filling looks the same in both places.
 * Only for a browser that already plans a family; a visitor just browsing sees the plain page
 * and no family is created for them.
 */
export function useMySummer(): Board | null {
  const [board, setBoard] = useState<Board | null>(null)
  useEffect(() => {
    const id = storedFamilyId()
    if (!id) return
    getBoard(id)
      .then(b => setBoard(b.ready && b.kids.length ? b : null))
      .catch(() => setBoard(null))
  }, [])
  return board
}

// Most camps still list last summer's sessions. Moved forward a year to the same weekday (52
// weeks), they line up with the family's summer, the way the board treats last-season camps.
const DAY = 86_400_000
function summerYear(board: Board): number {
  return Number((board.summer_start ?? board.weeks[0]?.week_of ?? '').slice(0, 4))
}
function forward(date: string, years: number): string {
  if (years <= 0) return date
  return new Date(Date.parse(date + 'T00:00:00Z') + years * 364 * DAY).toISOString().slice(0, 10)
}

/** A session's dates in the family's summer year: unchanged, or last year's moved forward. */
export function inMySummer(board: Board, s: { start_date: string; end_date: string }) {
  const years = summerYear(board) - Number(s.start_date.slice(0, 4))
  return { start: forward(s.start_date, years), end: forward(s.end_date, years), moved: years > 0 }
}

/** Each kid's weeks that a session's dates touch, inside their summer. */
export function weeksTouched(board: Board, start: string, end: string): Array<{ kid: string; cells: Cell[] }> {
  const inRange = new Set(board.weeks.filter(w => w.week_of <= end && w.week_end >= start).map(w => w.week_of))
  return board.kids
    .map(k => ({ kid: k.name, cells: k.cells.filter(c => inRange.has(c.week_of)) }))
    .filter(k => k.cells.length > 0)
}

// The board's words, said about the family's own week.
const WEEK_WORD: Record<StatusTone, [string, string]> = {
  needs: ['week open', 'weeks open'],
  stop: ['week closed', 'weeks closed'],
  caution: ['week in progress', 'weeks in progress'],
  go: ['week set', 'weeks set'],
  neutral: ['no camp needed', 'no camp needed'],
}

function phrase(cells: Cell[]): string {
  const counts: Partial<Record<StatusTone, number>> = {}
  for (const c of cells) counts[cellTone(c)] = (counts[cellTone(c)] ?? 0) + 1
  const tones = Object.keys(counts) as StatusTone[]
  const parts = tones.map(tone => {
    const n = counts[tone]!
    const [one, many] = WEEK_WORD[tone]
    return tone === 'neutral' ? one : n === 1 ? one : `${n} ${many}`
  })
  // A set week says what it's set with, so the parent sees what this session would clash with.
  const set = cells.find(c => cellTone(c) === 'go' && c.label)
  return parts.join(', ') + (set && tones.length === 1 ? `: ${set.label}` : '')
}

/** Under one session, per kid: their week marks, then "Maya: week open" or "Leo: week set: Save The Bay". */
export function SessionFit({ board, session }: { board: Board; session: { start_date: string; end_date: string } }) {
  const { start, end } = inMySummer(board, session)
  const fit = weeksTouched(board, start, end)
  if (!fit.length) return null
  return (
    <ul className="mt-1.5 space-y-0.5" aria-label="How it fits your summer">
      {fit.map(({ kid, cells }) => (
        <li key={kid} className="flex items-center gap-2 text-small text-ink">
          <span className="flex gap-0.5">{cells.map(c => <StatusDot key={c.week_of} tone={cellTone(c)} />)}</span>
          <span><span className="font-semibold">{kid}:</span> {phrase(cells)}</span>
        </li>
      ))}
    </ul>
  )
}

/** Above the sessions: how many land in weeks the family still needs to fill. */
export function SessionsFitLine({ board, sessions }: { board: Board; sessions: Array<{ start_date: string; end_date: string }> }) {
  const filling = sessions.filter(s => { const { start, end } = inMySummer(board, s)
    return weeksTouched(board, start, end).some(k => k.cells.some(c => cellTone(c) === 'needs')) }).length
  const moved = sessions.some(s => inMySummer(board, s).moved)
  return (
    <p className="mb-3 flex flex-wrap items-baseline gap-x-3 text-small text-muted">
      <span>
        {filling
          ? `${filling} of these session${sessions.length === 1 ? '' : 's'} fall${filling === 1 ? 's' : ''} in weeks you still need to fill.`
          : 'None of these sessions fall in weeks you still need to fill.'}
        {moved && ` Using last summer\u2019s dates moved to ${summerYear(board)}.`}
      </span>
      <TextLink href="/summer" arrow>Plan your summer</TextLink>
    </p>
  )
}

/**
 * The camp's weeks against the family's, as a calendar: the summer board's weeks across the top,
 * a row for this camp (its sessions shaded), then a row per kid with the board's own marks.
 * A week this camp runs that a kid still needs to fill is highlighted: the one thing to notice.
 */
export function CampCalendar({ board, sessions }: { board: Board; sessions: Array<{ start_date: string; end_date: string }> }) {
  const spans = sessions.map(s => inMySummer(board, s))
  const runs = (w: { week_of: string; week_end: string }) => spans.some(s => s.start <= w.week_end && s.end >= w.week_of)
  const day = (d: string) => new Date(d + 'T00:00:00').toLocaleDateString('en-US', { month: 'short', day: 'numeric' })
  const cols = { gridTemplateColumns: `4.5rem repeat(${board.weeks.length}, minmax(0, 1fr))` }
  return (
    <figure className="mb-6 overflow-x-auto rounded-lg border border-line bg-surface p-4">
      <div className="grid min-w-full gap-1 text-caption" style={cols} role="table" aria-label="This camp against your summer">
        <span role="columnheader" />
        {board.weeks.map((w, i) => (
          // Month on its own line where it starts, the day under it: the homepage calendar's axis.
          <span key={w.week_of} role="columnheader" className="text-center tabular-nums">
            <span className="block font-semibold text-ink">
              {i === 0 || w.week_of.slice(5, 7) !== board.weeks[i - 1].week_of.slice(5, 7) ? day(w.week_of).split(' ')[0] : '\u00a0'}
            </span>
            <span className="block text-muted">{day(w.week_of).split(' ')[1]}</span>
          </span>
        ))}
        <span role="rowheader" className="self-center font-semibold text-ink">This camp</span>
        {board.weeks.map(w => (
          <span key={w.week_of} role="cell" aria-label={`${day(w.week_of)}: ${runs(w) ? 'runs' : 'no session'}`}
            className={cx('h-6 rounded-sm', runs(w) ? 'bg-ink' : 'bg-tint')} />
        ))}
        {board.kids.map(k => (
          <KidRow key={k.name} name={k.name} cells={k.cells} runs={runs} weeks={board.weeks} day={day} />
        ))}
      </div>
      <figcaption className="mt-3 text-caption text-muted">
        Highlighted: weeks this camp runs that you still need to fill.
      </figcaption>
    </figure>
  )
}

function KidRow({ name, cells, runs, weeks, day }: {
  name: string; cells: Cell[]; weeks: Board['weeks']
  runs: (w: { week_of: string; week_end: string }) => boolean; day: (d: string) => string
}) {
  return (
    <>
      <span role="rowheader" className="self-center truncate font-semibold text-ink">{name}</span>
      {weeks.map(w => {
        const c = cells.find(x => x.week_of === w.week_of)
        const tone = c ? cellTone(c) : 'neutral'
        const fills = tone === 'needs' && runs(w)
        return (
          <span key={w.week_of} role="cell" className={cx('flex h-6 items-center justify-center rounded-sm', fills && NEEDS_FILL)}
            aria-label={`${name}, ${day(w.week_of)}: ${WEEK_WORD[tone][0]}${fills ? ', this camp runs' : ''}`}>
            <StatusDot tone={tone} />
          </span>
        )
      })}
    </>
  )
}
