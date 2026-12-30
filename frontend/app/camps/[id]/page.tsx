import { loadCamp } from '@/lib/camp-server'
import CampPage from './CampPage'

// The listing goes out in the page's HTML. The browser then asks for it again, because the server's
// copy can be ten minutes old and a session may have filled since.
export default async function CampDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params
  const loaded = await loadCamp(id)
  return <CampPage id={id} initial={loaded.state === 'found' ? loaded.camp : null} />
}
