// Hearts: save a camp and hear when its registration date is posted and when it opens.
// The first heart on a device asks for an email (a normal registration alert). Confirming it
// gives this browser a key (campfinder/alerts/hearts.py), so later hearts are one tap.
// The key lives in localStorage and goes in a header, never a URL.

import { signUpForAlerts } from '@/lib/alerts'
import { apiFetch } from '@/lib/net'

const API = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'
const KEY = 'bunkcheck.heartKey'
const EMAIL = 'bunkcheck.heartEmail'   // remembered so a second device-less heart isn't retyped
const CHANGED = 'bunkcheck:hearts'

export interface HeartedCamp {
  camp_id: string
  slug: string | null
  name: string
  city: string | null
  state: string | null
  opens_at: string | null
}

function read(name: string): string | null {
  try { return window.localStorage.getItem(name) } catch { return null }
}
function write(name: string, value: string | null) {
  try { value === null ? window.localStorage.removeItem(name) : window.localStorage.setItem(name, value) } catch { /* private window */ }
}

export const heartKey = () => (typeof window === 'undefined' ? null : read(KEY))
export const rememberedEmail = () => (typeof window === 'undefined' ? null : read(EMAIL))

/** Called by the alert confirm page with the key the API issued. */
export function saveHeartKey(key: string) {
  write(KEY, key)
  window.dispatchEvent(new Event(CHANGED))
}

export function onHeartsChanged(fn: () => void) {
  window.addEventListener(CHANGED, fn)
  return () => window.removeEventListener(CHANGED, fn)
}

async function call<T>(path: string, method = 'GET'): Promise<T> {
  const res = await apiFetch(`${API}/api/v1${path}`, { method, headers: { 'X-Heart-Key': heartKey() || '' }, cache: 'no-store' })
  const body = await res.json().catch(() => ({}))
  if (res.status === 401) write(KEY, null)   // revoked or reset: back to the email step
  if (!res.ok) throw Object.assign(new Error(body.detail || 'Something went wrong. Try again.'), { status: res.status })
  return body as T
}

// One list request per page load, shared by every heart on the page.
let cache: Promise<HeartedCamp[]> | null = null
export function listHearts(fresh = false): Promise<HeartedCamp[]> {
  if (!heartKey()) return Promise.resolve([])
  if (!cache || fresh) cache = call<{ camps: HeartedCamp[] }>('/hearts').then(r => r.camps).catch(() => [])
  return cache
}

export async function setHeart(campId: string, on: boolean) {
  await call(`/hearts/${campId}`, on ? 'PUT' : 'DELETE')
  cache = null
  window.dispatchEvent(new Event(CHANGED))
}

/** The first heart on this device: a normal alert sign-up with a confirm email. */
export async function firstHeart(campId: string, email: string) {
  await signUpForAlerts(campId, email)
  write(EMAIL, email.trim())
}
