// The public registration calendar, loaded on the server. Used by /registration-dates and by the
// winter calendar on the www home page. Only dates checked against the camp's own site, the same
// rule as the alerts (docs/registration-alerts.md).

const API = process.env.NEXT_PUBLIC_API_URL
  || (process.env.VERCEL ? 'https://api-production-4a03.up.railway.app' : 'http://localhost:8000')
const FRESH_FOR = 600

export interface CalendarOpening {
  id: string
  camp_id: string
  slug: string | null
  name: string
  city: string | null
  state: string | null
  opens_at: string
  has_time: boolean
  status: 'open' | 'upcoming'
  opens_for: string | null
  source_url: string | null
  checked_on: string | null
  from_owner: boolean
}

export interface WaitingCamp {
  camp_id: string
  slug: string | null
  name: string
  city: string | null
  state: string | null
}

/** Null when the API didn't answer, so a page can tell "no dates" from "didn't load". */
export async function loadRegistrationCalendar(): Promise<{ openings: CalendarOpening[]; not_posted: WaitingCamp[] } | null> {
  try {
    const res = await fetch(`${API}/api/v1/registration/calendar`, { next: { revalidate: FRESH_FOR } })
    if (!res.ok) return null
    const body = await res.json()
    return { openings: body.openings ?? [], not_posted: body.not_posted ?? [] }
  } catch {
    return null
  }
}
