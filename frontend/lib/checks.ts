// Parent checks: "still right" or "this is wrong" on a camp's facts (docs/parent-checks.md).
// No account. A report needs nothing; a "still right" counts once its address is proven.

import { authHeaders } from '@/lib/auth'
import { apiFetch } from '@/lib/net'

const API = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'
// The link token of an address this browser confirmed. With it, later answers count at once.
// It goes in a request body, never a URL.
const TOKEN = 'bunkcheck.checkToken'

export type Verdict = 'right' | 'wrong'
export type Basis = 'registered' | 'camp_site' | 'camp_told_me' | 'other'

export const BASIS: { value: Basis; label: string }[] = [
  { value: 'registered', label: 'I registered there' },
  { value: 'camp_site', label: "The camp's website" },
  { value: 'camp_told_me', label: 'The camp told me' },
  { value: 'other', label: 'Something else' },
]

export const SAYS_MAX = 280

export interface FactCheck {
  field: string
  label: string
  session_id: string | null
  session_name: string | null
  /** What the listing says now. null: not in the listing. */
  value: unknown
  shown: string
  /** Parents who say the value listed now is still right. 0 until two agree. */
  right_count: number
  /** The date of the newest of those answers. */
  latest_right: string | null
  /** A person has looked at a report and is asking the camp. */
  checking: boolean
}

export interface Answer {
  field: string
  session_id: string | null
  verdict: Verdict
  says?: string
  basis?: Basis | null
  evidence_url?: string | null
}

export interface PendingAnswer {
  camp_name: string
  label: string
  session_name: string | null
  verdict: Verdict
  shown: string
  says: string | null
}

export type ReporterStatus = 'pending' | 'on' | 'expired' | 'stopped'

export interface ReporterView {
  status: ReporterStatus
  email_hint: string | null
  answers: PendingAnswer[]
  /** The link from an email back: it can stop, nothing else. */
  stop_only?: boolean
}

async function call<T>(path: string, init: RequestInit = {}): Promise<T> {
  const res = await apiFetch(`${API}/api/v1${path}`, {
    ...init,
    headers: { 'Content-Type': 'application/json', ...(init.headers || {}) },
    cache: 'no-store',
  })
  const body = await res.json().catch(() => ({}))
  if (!res.ok) {
    const detail = Array.isArray(body.detail) ? "We couldn't read that. Check the email address and the link." : body.detail
    throw new Error(typeof detail === 'string' ? detail : 'Something went wrong. Try again in a minute.')
  }
  return body as T
}

export const getCampChecks = (camp: string) =>
  call<{ camp_id: string; facts: FactCheck[] }>(`/camps/${encodeURIComponent(camp)}/checks`).then(r => r.facts)

export async function sendChecks(camp: string, answers: Answer[], email: string | null, token: string | null) {
  return call<{ status: 'received' }>(`/camps/${encodeURIComponent(camp)}/checks`, {
    method: 'POST',
    headers: await authHeaders(),
    body: JSON.stringify({ answers, email: email || null, token: token || null }),
  })
}

export const getReporter = (token: string) => call<ReporterView>(`/checks/${encodeURIComponent(token)}`)
export const confirmReporter = (token: string) =>
  call<ReporterView>(`/checks/${encodeURIComponent(token)}/confirm`, { method: 'POST' })
export const stopReporter = (token: string) =>
  call<ReporterView>(`/checks/${encodeURIComponent(token)}/stop`, { method: 'POST' })

export function heldToken(): string | null {
  try { return window.localStorage.getItem(TOKEN) } catch { return null }
}
export function holdToken(token: string | null) {
  try { token ? window.localStorage.setItem(TOKEN, token) : window.localStorage.removeItem(TOKEN) } catch { /* private window */ }
}

const AVAILABILITY: Record<string, string> = { open: 'Open', waitlist: 'Waitlist', full: 'Full' }
const day = (iso: string, year = false) =>
  new Date(iso + 'T00:00:00').toLocaleDateString('en-US', { month: 'short', day: 'numeric', ...(year ? { year: 'numeric' } : {}) })

/** The listed value as the camp page writes it. Falls back to the API's own wording. */
export function factValue(fact: FactCheck): string {
  const v = fact.value
  if (v == null) return 'Not in the listing'
  if (fact.field === 'session_dates' && typeof v === 'object') {
    const { start, end } = v as { start?: string; end?: string }
    if (start && end) return `${day(start)} to ${day(end, true)}`
  }
  if (fact.field === 'session_availability' && typeof v === 'string') return AVAILABILITY[v] ?? fact.shown
  if (fact.field === 'is_active') return v ? 'Yes' : 'No'
  if (typeof v === 'boolean') return v ? 'Yes' : 'No'
  return fact.shown
}

export const isLink = (fact: FactCheck) =>
  (fact.field === 'website_url' || fact.field === 'registration_url') && typeof fact.value === 'string'

export const factKey = (f: { field: string; session_id: string | null }) => `${f.field}:${f.session_id ?? ''}`

/** What parents and our own checking say about one fact, for the camp page. Null: nothing to say yet. */
export function factNote(fact: FactCheck): string | null {
  if (fact.checking) return 'We\u2019re checking this with the camp.'
  if (fact.right_count >= 2 && fact.latest_right) {
    const when = new Date(fact.latest_right + 'T00:00:00').toLocaleDateString('en-US', { month: 'long', year: 'numeric' })
    return `${fact.right_count} parents say this is still right, ${when}.`
  }
  return null
}
