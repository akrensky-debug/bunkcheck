// Public "tell me when registration opens" alerts. No account: an email and a confirm link.
import { apiFetch } from '@/lib/net'

const API = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

/**
 * When we last checked a registration date on the camp's website, and the page we read
 * (campfinder/services/last_checked.py). With has_time false, `at` is a day ("2026-12-03").
 */
export interface LastChecked { at: string; has_time: boolean; url: string | null }

export interface CampRegistration {
  camp_id: string
  registration_url: string | null
  opens_at: string | null
  closes_at: string | null
  verified: boolean
  source_url: string | null
  last_checked: LastChecked | null
  alerts_waiting: number
}

export type AlertStatus = 'pending' | 'on' | 'stopped' | 'expired'

export interface AlertView {
  status: AlertStatus
  camp_id: string
  camp_name: string
  session_name: string | null
  email_hint: string
  opens_at: string | null
  closes_at: string | null
  registration_url: string | null
  heart_key?: string   // on a confirm: this browser can heart more camps without another email
}

async function call<T>(path: string, init: RequestInit = {}): Promise<T> {
  const res = await apiFetch(`${API}/api/v1${path}`, {
    ...init,
    headers: { 'Content-Type': 'application/json', ...(init.headers || {}) },
    cache: 'no-store',
  })
  const body = await res.json().catch(() => ({}))
  if (!res.ok) {
    const detail = Array.isArray(body.detail) ? "That doesn't look like an email address." : body.detail
    throw new Error(typeof detail === 'string' ? detail : 'Something went wrong')
  }
  return body as T
}

export const getCampRegistration = (campId: string) => call<CampRegistration>(`/camps/${campId}/registration`)
export const signUpForAlerts = (campId: string, email: string, sessionId?: string | null) =>
  call<{ status: 'check_email' }>(`/camps/${campId}/registration/alerts`, {
    method: 'POST', body: JSON.stringify({ email, session_id: sessionId || null }),
  })
export const getAlert = (token: string) => call<AlertView>(`/registration-alerts/${encodeURIComponent(token)}`)
export const confirmAlert = (token: string) =>
  call<AlertView>(`/registration-alerts/${encodeURIComponent(token)}/confirm`, { method: 'POST' })
export const stopAlert = (token: string) =>
  call<AlertView>(`/registration-alerts/${encodeURIComponent(token)}/stop`, { method: 'POST' })

/** A registration opening a person has checked on the camp's website. */
export interface Opening {
  camp_id: string
  slug: string | null
  name: string
  city: string | null
  state: string | null
  opens_at: string
  /** False when the camp gave a day and no time; opens_at is then midnight Eastern. */
  has_time: boolean
  source_url: string | null
  last_checked: LastChecked | null
}

export const getUpcomingOpenings = (limit = 5) =>
  call<{ openings: Opening[] }>(`/registration/upcoming?limit=${limit}`).then(r => r.openings)
