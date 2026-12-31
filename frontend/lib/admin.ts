// The admin overview: what has come in. Read-only. The API answers 404 to anyone whose
// account isn't marked admin in Supabase (campfinder/services/admin.py).
import { authHeaders } from '@/lib/auth'
import { apiFetch } from '@/lib/net'

const API = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

export interface Overview {
  generated_at: string
  counts: { waitlist: number; submissions_pending: number; claims_needing_review: number; alerts: number; camps_listed: number }
  waitlist: Array<{ email: string; state: string | null; town: string | null; kids_ages: number[]; created_at: string }>
  waitlist_by_state: Record<string, number>
  waitlist_shown: number
  submissions: Array<{
    name: string; city: string | null; state: string | null; website_url: string | null; email: string | null
    contact_name: string | null; contact_role: string | null; status: string; created_at: string
  }>
  claims: Array<{
    camp_name: string | null; email: string; name: string | null; role: string | null; status: string
    route: string | null; created_at: string; verified_at: string | null
  }>
  alerts: Array<{ camp_name: string | null; email: string; confirmed_at: string | null; unsubscribed_at: string | null; created_at: string }>
  usage: { days: number; events: Record<string, number>; capped: boolean }
}

/** The overview, or null when this account may not see it. Throws when the API can't be reached. */
export async function getOverview(): Promise<Overview | null> {
  const headers = await authHeaders()
  if (!headers.Authorization) return null
  const res = await apiFetch(`${API}/api/v1/admin/overview`, { headers, cache: 'no-store' })
  if (res.status === 404 || res.status === 401) return null
  if (!res.ok) throw new Error('The overview didn’t load. Try again in a minute.')
  return res.json()
}
