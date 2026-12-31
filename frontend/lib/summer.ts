import { authHeaders } from '@/lib/auth'
import type { StatusTone } from '@/components/ui'
import { apiFetch } from '@/lib/net'

const API = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

export type BriefField =
  | 'kids' | 'home' | 'school' | 'camp_weeks' | 'sleepaway' | 'care_hours' | 'interests'
  | 'weekly_budget' | 'max_drive_minutes' | 'booked_elsewhere'
export type Source = 'said' | 'looked_up' | 'last_year' | 'guessed'
export type Context = 'suggestions' | 'prices'

export interface Question { field: BriefField; prompt: string; help?: string | null; returning: boolean }
export interface Chip { field: BriefField; label: string; source: Source; why?: string | null }
export interface LaterItem { field: BriefField; prompt: string; why: 'skipped' | 'not_sure' }
/** One summer week: its Monday and Sunday, and the weekdays in it that are summer (5 for a full week). */
export interface Week { week_of: string; week_end: string; first_day: string; last_day: string; days: number }
export interface Brief { chips: Chip[]; next_question: Question | null; finish_later: LaterItem[]; weeks: Week[] }

export interface BriefKid { name?: string | null; age?: number | null; grade?: number | null; age_estimated?: boolean; interests?: string[]; notes?: string | null }
export interface WorkBlock { parent: string; days: string[]; start: string; end: string }
export interface AwayRange { start_date: string; end_date: string; label: string; child_name?: string | null }
export interface BriefUpdate {
  home_location?: string
  kids?: BriefKid[]
  school?: string
  summer_start?: string
  summer_end?: string
  camp_weeks?: string[]
  weekly_budget?: number
  max_drive_minutes?: number
  sleepaway?: boolean
  booked_elsewhere?: boolean
  work_schedule?: WorkBlock[]
  away?: AwayRange[]
}

export type PickState = 'idea' | 'chosen' | 'backup'
export type CellState = 'open' | 'ideas' | 'chosen' | 'registered' | 'waitlisted' | 'covered' | 'away' | 'not_needed'

export interface Pick {
  id: string
  camp_id: string
  session_id: string | null
  name: string
  city: string | null
  price: number | null
  weeks: number
  /** '$1,375 for 2 weeks' or '$350/week'. A session price is never shown as weekly. */
  price_label: string | null
  start_date: string | null
  end_date: string | null
  last_season?: boolean
  state: PickState
  note: string | null
}

export interface Option {
  camp_id: string
  name: string
  city: string
  distance_miles: number | null
  extended_care: boolean | null
  price_per_week: number | null
  price_label: string | null
  session_id: string
  start_date: string
  end_date: string
  last_season: boolean
}

export interface Cell {
  week_of: string
  state: CellState
  label: string | null
  hours: 'ok' | 'check' | 'short' | null
  hours_note: string | null
  /** A chosen session that runs several weeks: which of its weeks this is, and how many. */
  session_week: number | null
  session_weeks: number | null
  picks: Pick[]
  options: Option[]
}

export interface KidRow { name: string; age: number | null; planned: number; weeks_needed: number; cost: number; cells: Cell[] }

export interface Board {
  ready: boolean
  summer_start: string | null
  summer_end: string | null
  weeks: Week[]
  kids: KidRow[]
  planned: number
  weeks_needed: number
  cost: number
  start_with: string | null
  notes: string[]
}

async function call<T>(path: string, init: RequestInit = {}): Promise<T> {
  const res = await apiFetch(`${API}/api/v1${path}`, {
    ...init,
    headers: { 'Content-Type': 'application/json', ...(await authHeaders()), ...(init.headers || {}) },
    cache: 'no-store',
  })
  if (!res.ok) {
    let detail = 'Something went wrong. Try again.'
    try {
      const body = await res.json()
      if (typeof body.detail === 'string') detail = body.detail
    } catch {}
    throw new Error(detail)
  }
  return res.json()
}

const ctx = (c: Context[]) => (c.length ? '?' + c.map(x => `context=${x}`).join('&') : '')

export const getBrief = (familyId: string, c: Context[] = []) => call<Brief>(`/families/${familyId}/brief${ctx(c)}`)

export const answerBrief = (familyId: string, update: BriefUpdate, c: Context[] = []) =>
  call<Brief>(`/families/${familyId}/brief${ctx(c)}`, { method: 'PATCH', body: JSON.stringify(update) })

export const skipQuestion = (familyId: string, field: BriefField, notSure: boolean, c: Context[] = []) =>
  call<Brief>(`/families/${familyId}/brief/${field}/${notSure ? 'not-sure' : 'skip'}${ctx(c)}`, { method: 'POST' })

/** "That works": accept an answer we worked out, so it counts as the parent's own. */
export const confirmAnswer = (familyId: string, field: BriefField, c: Context[] = []) =>
  call<Brief>(`/families/${familyId}/brief/${field}/confirm${ctx(c)}`, { method: 'POST' })

export const getBoard = (familyId: string) => call<Board>(`/families/${familyId}/board`)

export const addPick = (familyId: string, body: {
  child_name: string; week_of: string; camp_id: string; session_id?: string | null; state?: PickState
}) => call<Board>(`/families/${familyId}/picks`, { method: 'POST', body: JSON.stringify(body) })

export const updatePick = (familyId: string, pickId: string, body: { state?: PickState; note?: string }) =>
  call<Board>(`/families/${familyId}/picks/${pickId}`, { method: 'PATCH', body: JSON.stringify(body) })

export const removePick = (familyId: string, pickId: string) =>
  call<Board>(`/families/${familyId}/picks/${pickId}`, { method: 'DELETE' })

export function fmtDay(d: string) {
  return new Date(d + 'T00:00:00').toLocaleDateString('en-US', { month: 'short', day: 'numeric' })
}

/**
 * A week by its name. A full week is "Week of Jun 21" ("Jun 21" short). A short one is named
 * by its days, so a parent never plans a week that is really the Friday school lets out:
 * "Fri, Jun 18 only", or "Jun 16 to 18".
 */
export function weekName(w: Week | undefined, weekOf: string, short = false) {
  if (!w || w.days >= 5 || w.days === 0) return short ? fmtDay(weekOf) : `Week of ${fmtDay(weekOf)}`
  const first = new Date(w.first_day + 'T00:00:00')
  if (w.days === 1) {
    const day = first.toLocaleDateString('en-US', { weekday: 'short' })
    return short ? `${day}, ${fmtDay(w.first_day)}` : `${day}, ${fmtDay(w.first_day)} only`
  }
  const last = new Date(w.last_day + 'T00:00:00')
  return first.getMonth() === last.getMonth()
    ? `${fmtDay(w.first_day)} to ${last.getDate()}`
    : `${fmtDay(w.first_day)} to ${fmtDay(w.last_day)}`
}

export function money(n: number) {
  return `$${Math.round(n).toLocaleString('en-US')}`
}

/** Each week's status. An open week needs the parent, so it is the yellow one. Hours that don't cover the family, or need checking, hold a week at caution. */
export const CELL_TONE: Record<CellState, StatusTone> = {
  registered: 'go', covered: 'go', away: 'go',
  chosen: 'caution', waitlisted: 'caution', ideas: 'caution',
  open: 'needs',
  not_needed: 'neutral',
}

export function cellTone(c: Cell): StatusTone {
  const t = CELL_TONE[c.state] ?? 'neutral'
  return t === 'go' && (c.hours === 'short' || c.hours === 'check') ? 'caution' : t
}

/** The words for each tone on the summer board: "6 set · 2 in progress · 2 open". */
export const TONE_WORD: Record<StatusTone, string> = {
  go: 'set', needs: 'open', caution: 'in progress', stop: 'closed', neutral: 'no camp needed',
}

/** One kid's weeks counted by tone, care-needed weeks only. */
export function toneCounts(kid: KidRow) {
  const n = { needs: 0, go: 0, caution: 0, stop: 0, neutral: 0 } satisfies Record<StatusTone, number>
  for (const c of kid.cells) n[cellTone(c)]++
  return n
}
