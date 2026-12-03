'use client'

import { useEffect, useState } from 'react'
import { heartKey, listHearts, onHeartsChanged, type HeartedCamp } from '@/lib/hearts'
import { List, Meta, Section } from '@/components/ui'
import HeartButton from '@/components/HeartButton'

const DAY = new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', weekday: 'short', month: 'short', day: 'numeric' })

/** The camps this device has hearted, with each one's date or "not posted yet". Hidden until there is one. */
export default function SavedCamps() {
  const [camps, setCamps] = useState<HeartedCamp[]>([])

  useEffect(() => {
    if (!heartKey()) return
    const load = (fresh = false) => listHearts(fresh).then(setCamps)
    load()
    return onHeartsChanged(() => load(true))
  }, [])

  if (!camps.length) return null
  return (
    <Section title="Your saved camps" description="We email you when each one posts its date, the day before it opens, and when it opens.">
      <List>
        {camps.map(c => (
          <li key={c.camp_id} className="flex items-center gap-2">
            <a href={`/camps/${c.slug || c.camp_id}`} className="block min-w-0 flex-1 rounded-md px-3 py-3 transition-colors duration-150 hover:bg-tint active:bg-tint">
              <span className="block font-semibold text-ink">{c.name}</span>
              <Meta parts={[[c.city, c.state].filter(Boolean).join(', '),
                !c.opens_at ? 'Not posted yet'
                  : new Date(c.opens_at).getTime() <= Date.now() ? 'Open now' : `Opens ${DAY.format(new Date(c.opens_at))}`]} />
            </a>
            <HeartButton campId={c.camp_id} campName={c.name} />
          </li>
        ))}
      </List>
    </Section>
  )
}
