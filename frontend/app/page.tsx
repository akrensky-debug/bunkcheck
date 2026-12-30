import type { Metadata } from 'next'
import { headers } from 'next/headers'
import { loadExample } from '@/lib/first-look'
import HomeClient from './HomeClient'

// Title and description come from app/layout.tsx.
export const metadata: Metadata = { alternates: { canonical: '/' } }

// The home page reads the visitor's rough location from Vercel's request headers (derived from
// their IP address) and hands it, rounded to about a kilometer, to their own browser. The browser
// asks the API for the nearest town we know, the same call "Use my location" makes, and puts it
// in the town box. Nothing is stored. Off Vercel, or outside the US, the box starts empty.
async function roughLocation(): Promise<{ lat: number; lng: number } | null> {
  const h = await headers() // async since Next 15
  if ((h.get('x-vercel-ip-country') || '') !== 'US') return null
  const lat = Number(h.get('x-vercel-ip-latitude'))
  const lng = Number(h.get('x-vercel-ip-longitude'))
  if (!Number.isFinite(lat) || !Number.isFinite(lng) || (!lat && !lng)) return null
  return { lat: Math.round(lat * 100) / 100, lng: Math.round(lng * 100) / 100 }
}

export default async function HomePage() {
  const [near, example] = await Promise.all([roughLocation(), loadExample()])
  return <HomeClient near={near} example={example} />
}
