'use client'

import { useEffect, useState } from 'react'
import { storedFamilyId } from '@/lib/agent'
import { cellTone, getBoard, type Board, type Cell } from '@/lib/summer'
import { StatusDot, TextLink, type StatusTone } from '@/components/ui'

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

/** Each kid's weeks that a session's dates touch, inside their summer. */
export function weeksTouched(board: Board, start: string, end: string): Array<{ kid: string; cells: Cell[] }> {
  const inRange = new Set(board.weeks.filter(w => w.week_of <= end && w.week_end >= start).map(w => w.week_of))
  return board.kids
    .map(k => ({ kid: k.name, cells: k.cells.filter(c => inRange.has(c.week_of)) }))
    .filter(k => k.cells.length > 0)
}

// The board's words, said about the family's own week.
const WEEK_WORD: Record<StatusTone, [string, string]> = {
  stop: ['week open', 'weeks open'],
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
export function SessionFit({ board, start, end }: { board: Board; start: string; end: string }) {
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
  const filling = sessions.filter(s => weeksTouched(board, s.start_date, s.end_date)
    .some(k => k.cells.some(c => cellTone(c) === 'stop'))).length
  return (
    <p className="mb-3 flex flex-wrap items-baseline gap-x-3 text-small text-muted">
      <span>
        {filling
          ? `${filling} of these session${sessions.length === 1 ? '' : 's'} fall${filling === 1 ? 's' : ''} in weeks you still need to fill.`
          : 'None of these sessions fall in weeks you still need to fill.'}
      </span>
      <TextLink href="/summer" arrow>Your summer</TextLink>
    </p>
  )
}
