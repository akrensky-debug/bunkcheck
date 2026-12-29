import type { CampDetail } from '@/lib/api'

const API = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

export type LoadedCamp = { state: 'found'; camp: CampDetail } | { state: 'missing' } | { state: 'unknown' }

/**
 * A camp, read on the server for its page: the tab and share title (layout.tsx) and the page's own
 * HTML (page.tsx), so search engines and assistants that don't run scripts can read the listing.
 * If the API is slow or down, answer 'unknown' and let the browser try: never 404 on a guess.
 * Next makes one request for all the calls in a page, and keeps the answer for ten minutes.
 */
export async function loadCamp(ref: string): Promise<LoadedCamp> {
  try {
    const res = await fetch(`${API}/api/v1/camps/${encodeURIComponent(ref)}`, {
      next: { revalidate: 600 }, signal: AbortSignal.timeout(5000),
    })
    if (res.status === 404) return { state: 'missing' }
    if (!res.ok) return { state: 'unknown' }
    return { state: 'found', camp: await res.json() }
  } catch {
    return { state: 'unknown' }
  }
}
