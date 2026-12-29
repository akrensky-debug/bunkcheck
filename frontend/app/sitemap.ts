import type { MetadataRoute } from 'next'
import { SITE_URL } from '@/lib/site'

const API = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

// Rebuilt at most every ten minutes, so a new camp shows up soon after it is published.
export const revalidate = 600

// The public pages that work on www whether or not the app is open there (lib/site-mode.ts).
const PAGES: Array<[string, number]> = [
  ['/', 1],
  ['/registration-dates', 0.8],
  ['/operators', 0.7],
  ['/operators/submit', 0.6],
  ['/operators/claim', 0.6],
  ['/connect', 0.6],
  ['/ranking', 0.5],
  ['/support', 0.4],
  ['/privacy', 0.2],
  ['/terms', 0.2],
]

async function campPages(): Promise<MetadataRoute.Sitemap> {
  try {
    const res = await fetch(`${API}/api/v1/sitemap/camps`, { next: { revalidate } })
    if (!res.ok) throw new Error(`The camp list answered ${res.status}`)
    const camps: Array<{ ref: string; updated: string | null }> = await res.json()
    return camps.map(c => ({
      url: `${SITE_URL}/camps/${encodeURIComponent(c.ref)}`,
      priority: 0.7,
      ...(c.updated ? { lastModified: c.updated } : {}),
    }))
  } catch (e) {
    // A build must not fail because the API is away. Once the site is live, let the error out:
    // Next then keeps serving the last good sitemap instead of one that lost every camp.
    if (process.env.NEXT_PHASE === 'phase-production-build') return []
    throw e
  }
}

export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  const pages = PAGES.map(([path, priority]) => ({ url: `${SITE_URL}${path === '/' ? '' : path}`, priority }))
  return [...pages, ...await campPages()]
}
