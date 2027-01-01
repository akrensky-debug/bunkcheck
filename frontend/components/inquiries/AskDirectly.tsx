import { Heading, Text, TextLink } from '@/components/ui'
import type { CampDetail } from '@/lib/api'

/** For a camp that hasn't confirmed a contact with us: how to ask it yourself. A form here would take
 *  her question and then refuse it. Nothing shows when we have no way to reach the camp. */
export default function AskDirectly({ camp }: { camp: Pick<CampDetail, 'name' | 'email' | 'phone' | 'website_url'> }) {
  if (!camp.email && !camp.phone && !camp.website_url) return null
  return (
    <section className="mb-4">
      <Heading level="h3" as="h2" id="ask-camp" className="mb-2 scroll-mt-24">Ask {camp.name}</Heading>
      <Text tone="muted">Have a question? Ask the camp directly.</Text>
      <ul className="mt-2 space-y-1 text-body">
        {camp.email && <li className="break-words"><TextLink href={`mailto:${camp.email}`}>{camp.email}</TextLink></li>}
        {camp.phone && <li><TextLink href={`tel:${camp.phone.split(/x/i)[0].replace(/[^\d+]/g, '')}`}>{camp.phone}</TextLink></li>}
        {camp.website_url && <li><TextLink href={camp.website_url}>Camp website</TextLink></li>}
      </ul>
    </section>
  )
}
