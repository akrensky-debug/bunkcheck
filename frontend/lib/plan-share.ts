import { authHeaders } from '@/lib/auth'
import { apiFetch } from '@/lib/net'

const API = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

export interface PlanShare { show_names: boolean; expires_at: string; open_count: number; last_opened_at: string | null }
export interface SharedCamp {
  camp_id: string
  name: string
  city: string | null
  start_date: string
  end_date: string
  dates_posted: boolean
  status: 'registered' | 'waitlisted' | 'picked'
}
export interface SharedPlan { kids: Array<{ label: string; camps: SharedCamp[] }>; expires_at: string }

async function call<T>(familyId: string, init: RequestInit = {}): Promise<T> {
  const res = await apiFetch(`${API}/api/v1/families/${familyId}/plan-share`, {
    ...init, headers: { 'Content-Type': 'application/json', ...(await authHeaders()) }, cache: 'no-store',
  })
  if (!res.ok) throw new Error('That didn’t work. Try again.')
  return res.status === 204 ? (undefined as T) : res.json()
}

export const getPlanShare = (familyId: string) => call<PlanShare | null>(familyId)
export const makePlanShare = (familyId: string, showNames: boolean) =>
  call<{ share: PlanShare; url: string }>(familyId, { method: 'POST', body: JSON.stringify({ show_names: showNames }) })
export const endPlanShare = (familyId: string) => call<void>(familyId, { method: 'DELETE' })

export async function openPlan(token: string): Promise<SharedPlan> {
  const res = await apiFetch(`${API}/api/v1/plans/${encodeURIComponent(token)}`, { cache: 'no-store' })
  if (res.status === 404) throw new Error('This link has expired, or the family turned it off. Ask them for a new one.')
  if (!res.ok) throw new Error('The plan didn’t load. Try again in a minute.')
  return res.json()
}
