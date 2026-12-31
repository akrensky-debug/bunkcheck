import type { Metadata } from 'next'
import { loadCamp } from '@/lib/camp-server'
import { sharedWeek, weekLabel } from '@/lib/share-week'
import CampPage from './CampPage'

type Props = { params: Promise<{ id: string }>; searchParams: Promise<{ week?: string | string[] }> }

// A shared week's link previews as the question a parent is asking. It carries only the camp and
// the week, never who is asking. Without ?week= the layout's camp metadata stands.
export async function generateMetadata({ params, searchParams }: Props): Promise<Metadata> {
  const day = sharedWeek((await searchParams).week)
  if (!day) return {}
  const loaded = await loadCamp((await params).id)
  if (loaded.state !== 'found') return {}
  const { camp } = loaded
  const place = [camp.city, camp.state].filter(Boolean).join(', ')
  const title = `Anyone going to ${camp.name} the week of ${weekLabel(day)}?`
  const description = `${camp.name}${place ? ` in ${place}` : ''}. Dates, prices and registration on Bunkcheck.`
  const path = `/camps/${camp.slug || camp.id}`
  return {
    title: `${title} | Bunkcheck`,
    description,
    alternates: { canonical: path },
    openGraph: { title, description, url: `${path}?week=${day}`, siteName: 'Bunkcheck', type: 'website' },
  }
}

// The listing goes out in the page's HTML. The browser then asks for it again, because the server's
// copy can be ten minutes old and a session may have filled since.
export default async function CampDetailPage({ params, searchParams }: Props) {
  const { id } = await params
  const loaded = await loadCamp(id)
  return <CampPage id={id} initial={loaded.state === 'found' ? loaded.camp : null} week={sharedWeek((await searchParams).week)} />
}
