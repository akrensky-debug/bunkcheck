import type { MetadataRoute } from 'next'
import { SITE_URL } from '@/lib/site'

const API = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

// Built when it's asked for, never at deploy time: a deploy restarts the API too, and a sitemap built
// in that minute was saved with no camps in it (31 December 2026). The camp list itself is kept for
// ten minutes, so a new camp shows up soon after it is published.
export const dynamic = 'force-dynamic'
const FRESH_FOR = 600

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

// If the API is away and we have no kept list, this throws and the sitemap answers 500. Google keeps
// the last one it read and tries again later. A sitemap without camps would tell it they are gone.
async function campPages(): Promise<MetadataRoute.Sitemap> {
  const res = await fetch(`${API}/api/v1/sitemap/camps`, { next: { revalidate: FRESH_FOR }, signal: AbortSignal.timeout(10000) })
  if (!res.ok) throw new Error(`The camp list answered ${res.status}`)
  const camps: Array<{ ref: string; updated: string | null }> = await res.json()
  if (!camps.length) throw new Error('The camp list came back empty')
  return camps.map(c => ({
    url: `${SITE_URL}/camps/${encodeURIComponent(c.ref)}`,
    priority: 0.7,
    ...(c.updated ? { lastModified: c.updated } : {}),
  }))
}

export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  const pages = PAGES.map(([path, priority]) => ({ url: `${SITE_URL}${path === '/' ? '' : path}`, priority }))
  return [...pages, ...await campPages()]
}
