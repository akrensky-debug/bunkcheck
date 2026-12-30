'use client'

import { lastCheckedWhen } from '@/components/camp/LastChecked'
import { useEffect, useRef, useState } from 'react'
import { getUpcomingOpenings, type Opening } from '@/lib/alerts'
import { countdown, dayCountdown, fmtDayOnly, fmtWhen } from '@/lib/booking'
import { Band, Heading, Icon, List, ListRow, Meta, Section, Text, TextLink, cx } from '@/components/ui'

const PROMISES: React.ReactNode[] = [
  'It’s free for parents. No ads.',
  <>Camps can&rsquo;t pay to rank. <a href="/ranking" className="font-semibold underline underline-offset-4">How we rank</a></>,
  'We tell you what we’ve checked, and what we haven’t.',
  'Your family’s data is yours. We never sell it.',
]

const ALSO: Array<{ label: string; href: string }> = [
  { label: 'Compare camps side by side', href: '/search' },
  { label: 'Get an email before registration opens', href: '/registration-dates' },
  { label: 'Keep allergies and pickup people in one place', href: '/kit' },
  { label: 'Share the calendar with your partner or the grandparents', href: '/household' },
]

/** Everything under the plan for a parent who is new here. Short on purpose: the plan is the pitch. */
export function Landing({ className }: { className?: string }) {
  return (
    <div className={cx('space-y-12', className)}>
      <OpeningSoon />
      <Section divided title="You can also">
        <ul className="space-y-2">
          {ALSO.map(a => <li key={a.href}><TextLink href={a.href} className="min-h-11">{a.label}</TextLink></li>)}
        </ul>
      </Section>
      <div className="border-t border-line pt-8">
        <Text variant="small" tone="muted">
          Free for parents. No ads. Camps can&rsquo;t pay to rank higher. <TextLink href="/ranking">How we rank</TextLink>.
          Run a camp? <TextLink href="/operators">Listing is free</TextLink>.
        </Text>
      </div>
    </div>
  )
}

/** What we promise a parent, on a full-width navy band: the page's one place for real weight. */
export function Promises() {
  return (
    <Band tone="ink">
      <section>
        <h2 className="font-display text-h2">Parent to parent</h2>
        <ul className="mt-4 grid gap-x-12 gap-y-3 sm:grid-cols-2">
          {PROMISES.map((line, i) => (
            <li key={i} className="flex items-start gap-3">
              <span className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-pill bg-highlight text-ink">
                <Icon name="check" size={12} />
              </span>
              <span>{line}</span>
            </li>
          ))}
        </ul>
      </section>
    </Band>
  )
}

/** Registration dates a person checked on the camp's website, soonest first. Hidden when there are none. */
function OpeningSoon() {
  const [openings, setOpenings] = useState<Opening[]>([])

  useEffect(() => {
    getUpcomingOpenings().then(setOpenings).catch(() => setOpenings([]))
  }, [])

  if (!openings.length) return null
  return (
    <section className="border-t border-line pt-8">
      <Heading level="h2">Registration opening soon</Heading>
      <Text tone="muted" variant="small" className="mt-2">
        Every date here is from the camp&rsquo;s website. Pick one and we&rsquo;ll give you a heads-up before it opens.
      </Text>
      <List className="mt-4">
        {openings.map(o => (
          <ListRow key={o.camp_id} href={`/camps/${o.slug || o.camp_id}`}>
            <div className="flex flex-wrap items-center justify-between gap-x-6 gap-y-2">
              <div>
                <p className="font-semibold text-ink">{o.name}</p>
                <Meta parts={[[o.city, o.state].filter(Boolean).join(', '), o.has_time ? countdown(o.opens_at) : dayCountdown(o.opens_at),
                  o.last_checked && `Last checked ${lastCheckedWhen(o.last_checked)}`]} />
              </div>
              <span className="rounded-pill bg-highlight px-3 py-1 text-small font-semibold text-ink">
                {o.has_time ? fmtWhen(o.opens_at) : fmtDayOnly(o.opens_at)}
              </span>
            </div>
          </ListRow>
        ))}
      </List>
      <Text variant="small" className="mt-3"><TextLink href="/registration-dates">Every date on one calendar</TextLink></Text>
    </section>
  )
}

// An example family, not real bookings: activity types, not camp names, and round example prices.
// Ten weeks from 21 June. Every block is two weeks, so its label fits on a phone.
type Block = { label: string; perWeek?: number; kind?: 'away' | 'open' }
const EXAMPLE: Array<{ kid: string; blocks: Block[] }> = [
  { kid: 'Maya, 8', blocks: [
    { label: 'Soccer', perWeek: 310 }, { label: 'STEM', perWeek: 395 }, { label: 'Away', kind: 'away' },
    { label: 'Sailing', perWeek: 420 }, { label: 'Art', perWeek: 285 },
  ] },
  { kid: 'Leo, 5', blocks: [
    { label: 'Nature', perWeek: 290 }, { label: 'Swim', perWeek: 240 }, { label: 'Away', kind: 'away' },
    { label: 'Open', kind: 'open' }, { label: 'Farm', perWeek: 330 },
  ] },
]
const WEEKS_PER_BLOCK = 2
// The day each week begins, by month.
const AXIS: Array<[string, number[]]> = [['June', [21, 28]], ['July', [5, 12, 19, 26]], ['August', [2, 9, 16, 23]]]
const MONTH_SPAN: Record<number, string> = { 2: 'col-span-2', 4: 'col-span-4' }

/**
 * The board is drawn whole and stays that way. The first time it scrolls into view, the open
 * weeks lift once, so the gap is what she notices. Nothing is ever hidden waiting for a scroll,
 * and nothing moves for people who ask for reduced motion.
 */
function useGapPulse() {
  const ref = useRef<HTMLDivElement>(null)
  useEffect(() => {
    const el = ref.current
    if (!el || !('IntersectionObserver' in window)) return
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return
    const io = new IntersectionObserver(([entry]) => {
      if (!entry.isIntersecting) return
      el.dataset.play = ''
      io.disconnect()
    }, { threshold: 0.35 })
    io.observe(el)
    return () => io.disconnect()
  }, [])
  return ref
}

const dollars = (n: number) => '$' + n.toLocaleString('en-US')

/** What the row covers, in words, so the chart needs no legend. Each camp shows its own price;
 *  the total is one line at the bottom, for reference. */
function rowSummary(blocks: Block[]) {
  const camp = blocks.filter(b => b.perWeek != null)
  const open = blocks.filter(b => b.kind === 'open').length * WEEKS_PER_BLOCK
  return camp.length * WEEKS_PER_BLOCK + ' weeks of camp' + (open ? ', ' + open + ' still open' : '')
}

const EXAMPLE_CAMP = EXAMPLE.flatMap(r => r.blocks).filter(b => b.perWeek != null)
const EXAMPLE_WEEKS = EXAMPLE_CAMP.length * WEEKS_PER_BLOCK
const EXAMPLE_TOTAL = EXAMPLE_CAMP.reduce((sum, b) => sum + b.perWeek! * WEEKS_PER_BLOCK, 0)

/**
 * The picture of where she's headed, drawn the way Tufte would: a real time axis, every label
 * on the thing it names, no box and no legend, and one saturated color, spent on the one week
 * that needs her attention. Each camp carries its own price; the total sits once, at the bottom.
 */
export function ExampleSummer({ title = 'Leo still needs two weeks in August.' }: { title?: string }) {
  return (
    <section>
      <Heading level="h2">{title}</Heading>
      <Text className="mt-2">An example summer for two kids. Prices are per week.</Text>
      {/* Wider than the text column on desktop, so it reads as a screen from the app. */}
      <SummerBoard className="mt-6 lg:-mx-16 lg:p-8" />
    </section>
  )
}

function SummerBoard({ className }: { className?: string }) {
  const board = useGapPulse()
  return (
      <div ref={board} className={cx('summer-board rounded-lg border border-line bg-surface p-4 shadow-soft sm:p-6', className)}>
        <div className="grid grid-cols-10 gap-1 border-b border-line pb-1 text-caption text-muted" aria-hidden="true">
          {AXIS.map(([month, days]) => (
            <div key={month} className={MONTH_SPAN[days.length]}>
              <p className="font-semibold text-ink">{month}</p>
              <div className={cx('grid tabular-nums', days.length === 2 ? 'grid-cols-2' : 'grid-cols-4')}>
                {days.map(d => <span key={d}>{d}</span>)}
              </div>
            </div>
          ))}
        </div>

        {EXAMPLE.map((row, r) => (
          <div key={row.kid} className="mt-4">
            <p className="text-small">
              <span className="font-semibold text-ink">{row.kid}</span>{' '}
              <span className="text-muted">{rowSummary(row.blocks)}</span>
            </p>
            <ul className="mt-1 grid grid-cols-5 gap-1">
              {row.blocks.map((b, i) => (
                <li
                  key={i}
                  data-open={b.kind === 'open' ? '' : undefined}
                  className={cx(
                    'summer-block flex h-12 flex-col sm:h-14 justify-center overflow-hidden rounded-sm px-2 text-caption',
                    b.kind === 'open' ? 'bg-highlight text-ink' : b.kind === 'away' ? 'text-muted' : 'bg-tint text-ink',
                  )}
                >
                  <span className="truncate font-semibold">{b.label}</span>
                  {b.perWeek != null && <span className="truncate text-muted tabular-nums">{dollars(b.perWeek)}</span>}
                  {/* Phones have no room for it, and the axis already shows the two weeks. */}
                  {b.kind === 'open' && <span className="hidden truncate sm:block">2 weeks</span>}
                </li>
              ))}
            </ul>
          </div>
        ))}
        <p className="mt-4 border-t border-line pt-3 text-small text-muted">
          Both kids so far: {EXAMPLE_WEEKS} weeks of camp, <span className="tabular-nums">{dollars(EXAMPLE_TOTAL)}</span>
        </p>
      </div>
  )
}
