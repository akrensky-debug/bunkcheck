// Eight weeks of real camps near a town, before anyone has an account (POST /summer/first-look).
import { apiFetch } from '@/lib/net'

const API = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

export interface LookCamp {
  camp_id: string
  slug: string | null
  name: string
  city: string
  state: string
  price: number | null
  /** '$350/week', or what the camp says instead: 'Rates on request'. */
  price_label: string
  start_date: string
  end_date: string
  updated: string | null
}
export interface LookKid { age: number | null; camp: LookCamp | null; others: number; ran_last_year: number }
export interface LookWeek { week_of: string; kids: LookKid[] }
export interface FirstLook {
  location: string
  location_found: boolean
  season: number
  camps_nearby: number
  weeks: LookWeek[]
  updated_from: string | null
  updated_to: string | null
}

/** The API takes at most this many kids. */
export const MAX_KIDS = 4

// The example a visitor sees before telling us anything: camps near Providence for any age. It
// names no kids, so the page never says "both kids" to someone who hasn't said they have two.
export const EXAMPLE: { location: string; ages: number[] } = { location: 'Providence, RI', ages: [] }

async function ask(location: string, ages: number[], init: RequestInit): Promise<FirstLook> {
  const res = await apiFetch(`${API}/api/v1/summer/first-look`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ location: location.slice(0, 80), ages: ages.slice(0, MAX_KIDS) }),
    ...init,
  })
  if (!res.ok) throw new Error('Couldn\u2019t load camps. Try again.')
  return res.json()
}

export const firstLook = (location: string, ages: number[]) => ask(location, ages, { cache: 'no-store' })

/**
 * The example on the home page: real listings, read on the server and kept for an hour, so it can't
 * go stale the way a typed-in one would. If the API is slow or down, the page shows without it.
 */
export async function loadExample(): Promise<FirstLook | null> {
  try {
    const look = await ask(EXAMPLE.location, EXAMPLE.ages, { next: { revalidate: 3600 }, signal: AbortSignal.timeout(4000) })
    return look.weeks.some(w => w.kids.some(k => k.camp)) ? look : null
  } catch {
    return null
  }
}
