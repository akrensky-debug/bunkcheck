'use client'

import { useEffect, useState } from 'react'
import { useParams } from 'next/navigation'
import { openPlan, type SharedCamp, type SharedPlan } from '@/lib/plan-share'
import { Container, Heading, List, ListRow, Meta, Section, StatusMark, Text, TextLink } from '@/components/ui'
import { fmtDay } from '@/lib/summer'

const STATUS = {
  registered: { tone: 'go', label: 'Registered' },
  waitlisted: { tone: 'caution', label: 'Waitlisted' },
  picked: { tone: 'caution', label: 'Picked, not registered yet' },
} as const

const when = (c: SharedCamp) => c.dates_posted
  ? `${fmtDay(c.start_date)} to ${fmtDay(c.end_date)}`
  : `Week of ${fmtDay(c.start_date)}. The camp hasn’t posted this summer’s dates`

/** A friend's view of a family's summer (services/plan_share.py). No account, nothing to change. */
export default function SharedPlanPage() {
  const { token } = useParams<{ token: string }>()
  const [plan, setPlan] = useState<SharedPlan | null>(null)
  const [error, setError] = useState('')

  useEffect(() => { openPlan(token).then(setPlan).catch(e => setError((e as Error).message)) }, [token])

  if (!plan) {
    return (
      <Container size="narrow" className="space-y-3 py-16 sm:py-24">
        <Heading level="h1">{error ? 'We can’t open this plan' : 'Loading…'}</Heading>
        {error && <Text tone="muted">{error}</Text>}
      </Container>
    )
  }

  const empty = plan.kids.every(k => !k.camps.length)
  return (
    <Container size="narrow" className="space-y-12 py-12 sm:py-16">
      <header className="space-y-3">
        <Heading level="h1">A friend&rsquo;s summer plan</Heading>
        <Text tone="muted">
          {empty
            ? 'They haven’t picked any camps yet. Keep this link: the page fills in as they do.'
            : 'Tap a camp to see its dates and price. The heart on its page gets you an email before registration opens.'}
        </Text>
      </header>
      {plan.kids.filter(k => k.camps.length).map(kid => (
        <Section key={kid.label} title={kid.label} level="h3">
          <List>
            {kid.camps.map(c => (
              <ListRow key={`${c.camp_id}-${c.start_date}`} href={`/camps/${c.camp_id}`}>
                <div className="flex flex-wrap items-start justify-between gap-x-6 gap-y-2">
                  <div className="min-w-0">
                    <p className="font-semibold text-ink">{c.name}</p>
                    <Meta parts={[when(c), c.city]} />
                  </div>
                  <StatusMark tone={STATUS[c.status].tone}>{STATUS[c.status].label}</StatusMark>
                </div>
              </ListRow>
            ))}
          </List>
        </Section>
      ))}
      <Text variant="small" tone="muted">
        Shared by a family on Bunkcheck. It can change, and they can turn it off at any time.{' '}
        <TextLink href="/">See what Bunkcheck does</TextLink>
      </Text>
    </Container>
  )
}
