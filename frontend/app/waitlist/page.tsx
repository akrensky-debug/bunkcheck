import type { Metadata } from 'next'
import { HandRaiserForm } from '@/components/home/HandRaiser'
import { ExampleSummer, Promises } from '@/components/home/Landing'
import { WinterCalendar } from '@/components/home/WinterCalendar'
import { Band, Text, TextLink, cx } from '@/components/ui'
import { loadRegistrationCalendar } from '@/lib/registration-calendar'

// The public front door while the app itself lives on dev.bunkcheck.ai. On a hand-raiser host
// (lib/site-mode.ts) the middleware serves this page at "/".
export const metadata: Metadata = {
  title: 'Bunkcheck: AI summer camp planner for New England families',
  description: 'An AI summer camp planner built by parents. More than 450 New England camps in one place. Opening state by state.',
  alternates: { canonical: '/' },
}

// Static, rebuilt at most every 10 minutes, so the calendar keeps up and the page stays fast. If
// the API is down at build time the calendar is left out until the next rebuild.
export const revalidate = 600

export default async function HandRaiserPage() {
  const openings = ((await loadRegistrationCalendar())?.openings ?? []).filter(o => o.status === 'upcoming')
  const winter = openings.length > 0
  return (
    <div className={cx('mx-auto px-4 sm:px-6', winter ? 'max-w-wide' : 'max-w-narrow')}>
      {/* The ask on the left, this winter's registration days on the right. On a phone the ask
          comes first, whole, with its button on the first screen. */}
      <div className="grid gap-12 pb-16 pt-6 sm:pt-16 lg:grid-cols-5 lg:pt-20">
        <div className={winter ? 'lg:col-span-3' : 'lg:col-span-5'}>
          <h1 className="font-display text-display text-ink">
            {/* Three lines, broken where the sentence turns. Only a phone narrower than 360px wraps one. */}
            <span className="block">Planning summer</span>
            <span className="block">shouldn&rsquo;t take</span>
            <span className="marker whitespace-nowrap">all winter.</span>
          </h1>
          {/* From Andrew's copy of 19 November 2026, cut to what a parent needs before the form. */}
          <p className="mt-5 max-w-measure text-lead text-muted">
            More than 450 New England summer camps, with their latest dates, costs and details, all in
            one place. Soon you&rsquo;ll plan the whole summer here too, state by state.
          </p>
          <p className="mt-6 font-semibold text-ink sm:mt-8">
            Want a spot when we open in your state?
          </p>
          <div className="mt-3 max-w-narrow">
            <HandRaiserForm />
          </div>
        </div>
        {winter && <WinterCalendar openings={openings} className="lg:col-span-2" />}
      </div>

      {/* Show the product on tint, then the promises on navy, back to back; then paper. */}
      <Band tone="tint"><ExampleSummer title="What you&rsquo;re in line for" /></Band>
      <Promises />
      <div className="mx-auto max-w-narrow pt-12">
        <Text variant="small" tone="muted">
          Run a camp? <TextLink href="/operators">Listing is free</TextLink>
        </Text>
      </div>
    </div>
  )
}
