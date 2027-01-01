import { apiFetch } from '@/lib/net'
const API = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

export interface CampSearchResult {
  id: string
  slug?: string | null
  name: string
  city: string
  state: string
  camp_type: string
  /** Everything the camp offers. A camp with day and overnight places has two of these. */
  is_day_camp?: boolean
  is_sleepaway?: boolean
  primary_categories: string[]
  age_min: number | null
  age_max: number | null
  /** Who the camp is for in its own words: "Ages 5 to 12", or "Grades K to 5" when it gives only grades. */
  ages_label?: string | null
  price_per_week: number | null
  price_min: number | null
  price_max: number | null
  /** Lowest weekly price on file; null when the camp hasn't posted one per week. */
  weekly_price?: number | null
  /** The price as a parent reads it: '$350/week', '$900 to $1,200 per session', 'Price not posted'. */
  price_label?: string
  /** null: the listing doesn't say. Not a no. */
  transportation: boolean | null
  extended_care: boolean | null
  meals_included: boolean | null
  financial_aid: boolean | null
  aca_accredited: boolean | null
  verification_status: string
  season_year?: number | null
  /** Price and dates are from last season; the camp hasn't posted the new one yet. */
  last_season?: boolean
  description_short: string | null
  hero_image_url: string | null
  distance_miles: number | null
  match_score: number | null
  match_reasons: string[]
  detail_url: string | null
}

export interface SearchResponse {
  results: CampSearchResult[]
  total: number
  /** The town searched, as the API understood it ("South Kingstown, RI"). */
  location: string
  /** False when the API doesn't know the town, so nothing was searched. */
  location_found?: boolean
  radius_miles: number
}

/** Towns we know that start with what's typed, for the Where box. */
export async function placeSuggestions(q: string): Promise<string[]> {
  if (q.trim().length < 2) return []
  const res = await apiFetch(`${API}/api/v1/places?q=${encodeURIComponent(q.trim())}`, { cache: 'no-store' }).catch(() => null)
  return res?.ok ? res.json() : []
}

/** A cost beyond tuition, as the camp posts it. */
export interface Fee {
  name: string
  amount: number
  per: 'once' | 'year' | 'summer' | 'session' | 'week' | 'day' | 'hour'
  required: boolean
  note?: string | null
  source_url?: string | null
}

const FEE_UNIT: Record<Fee['per'], string> = {
  once: 'once', year: 'a year', summer: 'for the summer', session: 'a session', week: 'a week', day: 'a day',
  hour: 'an hour',
}

/** "$125 a year" */
export function feeAmount(fee: Pick<Fee, 'amount' | 'per'>): string {
  return `$${Math.round(fee.amount).toLocaleString('en-US')} ${FEE_UNIT[fee.per]}`
}

export interface SessionSummary {
  id: string
  name: string | null
  start_date: string
  end_date: string
  price: number | null
  availability: string
  full_season: boolean
  spots_total?: number | null
  spots_available?: number | null   // null: unknown, not full
  spots_updated_at?: string | null
  spots_source?: 'owner' | 'team' | 'import' | null
}

/** "3 spots left · from the camp, Oct 5" — or null when we don't know. */
export function spotsLine(s: SessionSummary): string | null {
  if (s.spots_available == null) return null
  const n = s.spots_available
  const what = n === 0 ? 'No spots left' : `${n} spot${n === 1 ? '' : 's'} left`
  const who = s.spots_source === 'owner' ? 'from the camp' : s.spots_source === 'team' ? 'checked by our team' : null
  const when = s.spots_updated_at
    ? new Date(s.spots_updated_at).toLocaleDateString('en-US', { month: 'short', day: 'numeric', timeZone: 'America/New_York' }) : null
  return [what, [who, when].filter(Boolean).join(', ')].filter(Boolean).join(' · ')
}

export interface TrustSummary {
  verification_status: string
  last_updated: string | null
  fields_verified: string[]
  fields_unverified: string[]
  fields_missing: string[]
  accreditation: { status: string; source: string | null }
  confirmed_by_camp_at?: string | null
}

/** Where a camp's map is centered. `exact` is false when we only know the town. */
export interface MapPoint { lat: number; lng: number; exact: boolean }
export interface CampDistance { from_town: string; miles: number; exact: boolean }

/** Straight line miles from a town to a camp. */
export async function campDistance(ref: string, town: string): Promise<CampDistance> {
  const res = await apiFetch(`${API}/api/v1/camps/${encodeURIComponent(ref)}/distance?town=${encodeURIComponent(town)}`)
  if (!res.ok) throw new Error('We couldn\u2019t work out the distance.')
  return res.json()
}

export interface CampDetail extends CampSearchResult {
  /** Missing from an API older than this page. */
  map_point?: MapPoint | null
  /** The camp has a confirmed contact, so a question sent through us reaches someone. */
  takes_questions?: boolean
  operator_name: string | null
  website_url: string | null
  registration_url: string | null
  email: string | null
  phone: string | null
  street_address: string | null
  zip: string
  region: string | null
  description_full: string | null
  activities: string[]
  indoor_outdoor: string | null
  gender_policy: string | null
  refund_policy_summary: string | null
  fees?: Fee[]
  /** The camp posts no tuition and says families should ask for rates. */
  /** What coming by day costs, at a camp that also has overnight places. price_per_week may be the overnight price. */
  day_price_label?: string | null
  price_on_request?: boolean
  /** A current state youth camp license we matched. Missing means not matched, never "unlicensed". */
  license?: { state: string; number: string; expires: string } | null
  special_needs_notes: string | null
  swim_waterfront_notes: string | null
  aca_source_url: string | null
  last_updated_date: string | null
  season_note?: string | null
  sessions: SessionSummary[]
  trust_summary: TrustSummary
}

/** The town we know nearest a position, for "Near me". The position is not stored. */
export async function nearestPlace(lat: number, lng: number): Promise<string> {
  // About 1 km is plenty to pick a town, and it's all we send. A POST keeps it out of request logs.
  if (!Number.isFinite(lat) || !Number.isFinite(lng)) throw new Error('Couldn\u2019t read your location. Type your town instead.')
  const res = await apiFetch(`${API}/api/v1/places/nearest`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ lat: Math.round(lat * 100) / 100, lng: Math.round(lng * 100) / 100 }),
    cache: 'no-store',
    signal: AbortSignal.timeout(8000),
  }).catch(() => { throw new Error('Couldn\u2019t look up your town. Type it instead.') })
  if (res.status === 404 || res.status === 429) {
    const body = await res.json().catch(() => ({}))
    throw new Error(typeof body.detail === 'string' ? body.detail : 'We don\u2019t have camps near you yet.')
  }
  if (!res.ok) throw new Error('Couldn\u2019t look up your town. Type it instead.')
  const town = (await res.json()).location
  if (typeof town !== 'string' || !town) throw new Error('Couldn\u2019t look up your town. Type it instead.')
  return town
}

export async function searchCamps(params: {
  location: string
  age?: number
  camp_type?: string
  categories?: string[]
  max_price_per_week?: number
  limit?: number
  sort?: 'best_match' | 'distance'
}): Promise<SearchResponse> {
  const res = await apiFetch(`${API}/api/v1/search`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ ...params, limit: params.limit ?? 20 }),
    cache: 'no-store',
  })
  if (!res.ok) throw new Error('Search failed')
  return res.json()
}

export async function getCamp(id: string): Promise<CampDetail> {
  const res = await apiFetch(`${API}/api/v1/camps/${encodeURIComponent(id)}`, { cache: 'no-store' })
  if (!res.ok) throw Object.assign(new Error('Camp not found'), { status: res.status })
  return res.json()
}

// Field names match CampSubmissionCreate (campfinder/models/operator.py);
// tests/test_submission_contract.py checks they still do.
export async function submitCamp(data: {
  name: string
  city: string
  state: string
  email: string
  camp_type?: string
  contact_name?: string
  phone?: string
  website_url?: string
  description?: string
  age_min?: number
  age_max?: number
  primary_categories?: string[]
  notes?: string
}): Promise<{ id: string; name: string }> {
  const res = await apiFetch(`${API}/api/v1/submissions`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
  if (!res.ok) {
    // A limit (429) explains itself; a field error (422) comes back as a list, so say it plainly.
    const detail = await res.json().then(b => b?.detail).catch(() => null)
    throw new Error(typeof detail === 'string' ? detail : 'Something in the form needs another look.')
  }
  return res.json()
}
