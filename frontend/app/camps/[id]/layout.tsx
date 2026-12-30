import type { Metadata } from 'next'
import { notFound } from 'next/navigation'
import { loadCamp } from '@/lib/camp-server'

function clip(text: string, max = 160): string {
  if (text.length <= max) return text
  const cut = text.slice(0, max - 1)
  return `${cut.slice(0, cut.lastIndexOf(' '))}…`
}

// Names the camp in the tab, a search result and a shared link, and answers 404 for a camp that
// doesn't exist. Next 15 hands params over as a promise.
export async function generateMetadata({ params }: { params: Promise<{ id: string }> }): Promise<Metadata> {
  const loaded = await loadCamp((await params).id)
  if (loaded.state === 'missing') return { title: 'Camp not found | Bunkcheck', robots: { index: false } }
  if (loaded.state !== 'found') return {}

  const { camp } = loaded
  const place = [camp.city, camp.state].filter(Boolean).join(', ')
  const title = `${camp.name}${place ? ` in ${place}` : ''} | Bunkcheck`
  const description = clip(
    camp.description_short
      || `Dates, prices and logistics for ${camp.name}${place ? ` in ${place}` : ''}, and what Bunkcheck has checked.`,
  )
  const path = `/camps/${camp.slug || camp.id}`
  return {
    title,
    description,
    alternates: { canonical: path },
    openGraph: { title, description, url: path, siteName: 'Bunkcheck', type: 'website' },
  }
}

export default async function CampLayout({ children, params }: { children: React.ReactNode; params: Promise<{ id: string }> }) {
  if ((await loadCamp((await params).id)).state === 'missing') notFound()
  return children
}
