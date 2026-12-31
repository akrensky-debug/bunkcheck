import { loadCamp } from '@/lib/camp-server'

// The camp page's map thumbnail. We fetch it from the US Geological Survey and pass it on, so the
// service never sees who is looking at which camp, and the browser loads images only from us. The
// National Map is public domain and needs no key. The point always comes from the listing, never
// from the address bar, so this can't be used to fetch anything else.
const USGS = 'https://basemap.nationalmap.gov/arcgis/rest/services/USGSTopo/MapServer/export'
const WIDTH = 384
const HEIGHT = 288
// Half the height of the view: a few streets around an address, or a whole town when that's all we know.
const METERS = { exact: 1500, town: 6000 }
const EARTH = 6378137

export async function GET(_req: Request, { params }: { params: Promise<{ id: string }> }) {
  const loaded = await loadCamp((await params).id)
  const point = loaded.state === 'found' ? loaded.camp.map_point : null
  if (!point) return new Response(null, { status: loaded.state === 'unknown' ? 503 : 404 })

  // Web Mercator stretches with latitude, so ground meters are scaled to match.
  const lat = (point.lat * Math.PI) / 180
  const x = (EARTH * point.lng * Math.PI) / 180
  const y = EARTH * Math.log(Math.tan(Math.PI / 4 + lat / 2))
  const h = (point.exact ? METERS.exact : METERS.town) / Math.cos(lat)
  const w = (h * WIDTH) / HEIGHT
  const query = new URLSearchParams({
    bbox: [x - w, y - h, x + w, y + h].map(v => v.toFixed(1)).join(','),
    bboxSR: '3857', imageSR: '3857', size: `${WIDTH},${HEIGHT}`, format: 'png', f: 'image',
  })
  try {
    const res = await fetch(`${USGS}?${query}`, { signal: AbortSignal.timeout(8000), next: { revalidate: 2592000 } })
    if (!res.ok || !res.headers.get('content-type')?.startsWith('image/')) throw new Error(`USGS answered ${res.status}`)
    return new Response(await res.arrayBuffer(), {
      headers: {
        'Content-Type': 'image/png',
        // The page's link carries the point (?at=), so a camp that moves gets a new address.
        'Cache-Control': 'public, max-age=86400, s-maxage=2592000',
        'X-Robots-Tag': 'noindex',
      },
    })
  } catch {
    return new Response(null, { status: 502 })
  }
}
