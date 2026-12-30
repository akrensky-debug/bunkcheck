'use client'

import { useState } from 'react'
import HeartButton from '@/components/HeartButton'
import { Heading, Text, TextLink, cx } from '@/components/ui'
import type { CalendarOpening } from '@/lib/registration-calendar'

// The days camps open registration, on a wall calendar. The yellow is the same highlighter that
// marks "all winter." in the headline, and it means one thing here: a camp opens that day.
// Days are Eastern, worked out on the server and in the browser the same way.

const TZ = 'America/New_York'
const MONTHS_SHOWN = 2
const DAY_KEY = new Intl.DateTimeFormat('en-CA', { timeZone: TZ, year: 'numeric', month: '2-digit', day: '2-digit' })
const TIME = new Intl.DateTimeFormat('en-US', { timeZone: TZ, hour: 'numeric', minute: '2-digit' })
// Calendar days are formatted at noon UTC, so no zone moves them.
const utc = (key: string) => new Date(`${key}T12:00:00Z`)
const MONTH = new Intl.DateTimeFormat('en-US', { timeZone: 'UTC', month: 'long' })
const MONTH_YEAR = new Intl.DateTimeFormat('en-US', { timeZone: 'UTC', month: 'long', year: 'numeric' })
const LONG_DAY = new Intl.DateTimeFormat('en-US', { timeZone: 'UTC', weekday: 'long', month: 'long', day: 'numeric' })
const WEEKDAYS = [['S', 'Sunday'], ['M', 'Monday'], ['T', 'Tuesday'], ['W', 'Wednesday'], ['T', 'Thursday'], ['F', 'Friday'], ['S', 'Saturday']]

/** "9 a.m.", "noon", "10:30 a.m.": the way Andrew's copy writes a time. */
function clock(iso: string) {
  const t = TIME.format(new Date(iso)).replace(':00', '').replace(/\s?AM/, ' a.m.').replace(/\s?PM/, ' p.m.')
  return t === '12 p.m.' ? 'noon' : t
}

/** "2027-01" and one more month: "2027-02". */
function nextMonth(month: string) {
  const [y, m] = month.split('-').map(Number)
  return m === 12 ? `${y + 1}-01` : `${y}-${String(m + 1).padStart(2, '0')}`
}

export function WinterCalendar({ openings, className }: { openings: CalendarOpening[]; className?: string }) {
  const byDay = new Map<string, CalendarOpening[]>()
  for (const o of openings) {
    const key = DAY_KEY.format(new Date(o.opens_at))
    byDay.set(key, [...(byDay.get(key) ?? []), o])
  }
  const days = [...byDay.keys()].sort()
  const [picked, setPicked] = useState(days[0])

  const months = [days[0].slice(0, 7)]
  while (months.length < MONTHS_SHOWN) months.push(nextMonth(months[months.length - 1]))

  return (
    <section className={className} aria-labelledby="winter-days">
      <Heading level="h2" id="winter-days">This winter&rsquo;s registration days</Heading>
      <Text variant="small" tone="muted" className="mt-2">
        Camps open on the yellow days. Tap one to see who. Dates come from each camp&rsquo;s own site.
      </Text>
      <div className="mt-6 space-y-8">
        {months.map(m => <Month key={m} month={m} byDay={byDay} picked={picked} onPick={setPicked} />)}
      </div>
      <Text variant="small" className="mt-6">
        <TextLink href="/registration-dates">
          {openings.length === 1 ? 'See it on the full calendar' : `See all ${openings.length} dates`}
        </TextLink>
      </Text>
    </section>
  )
}

function Month({ month, byDay, picked, onPick }: {
  month: string
  byDay: Map<string, CalendarOpening[]>
  picked: string
  onPick: (day: string) => void
}) {
  const [y, m] = month.split('-').map(Number)
  const blanks = new Date(Date.UTC(y, m - 1, 1)).getUTCDay()
  const length = new Date(Date.UTC(y, m, 0)).getUTCDate()
  const camps = picked.startsWith(month) ? byDay.get(picked) : undefined

  return (
    <div>
      <Heading level="h3">{MONTH_YEAR.format(utc(`${month}-01`))}</Heading>
      <div className="mt-2 grid grid-cols-7 gap-1 text-center text-small tabular-nums">
        {WEEKDAYS.map(([letter, name]) => (
          <abbr key={name} title={name} className="pb-1 text-caption text-muted no-underline">{letter}</abbr>
        ))}
        {Array.from({ length: blanks }, (_, i) => <span key={`blank-${i}`} aria-hidden="true" />)}
        {Array.from({ length }, (_, i) => {
          const key = `${month}-${String(i + 1).padStart(2, '0')}`
          const count = byDay.get(key)?.length ?? 0
          if (!count) return <span key={key} className="flex h-10 items-center justify-center text-muted">{i + 1}</span>
          return (
            <button
              key={key}
              type="button"
              aria-pressed={picked === key}
              aria-label={`${MONTH.format(utc(key))} ${i + 1}: ${count} ${count === 1 ? 'camp opens' : 'camps open'}`}
              onClick={() => onPick(key)}
              className={cx(
                'press flex h-10 items-center justify-center rounded-sm bg-highlight font-semibold text-ink',
                picked === key && 'ring-2 ring-inset ring-ink',
              )}
            >
              {i + 1}
            </button>
          )
        })}
      </div>

      {/* Under the month it belongs to, so the answer is next to the day she tapped. */}
      <div aria-live="polite">
        {camps && (
          <div className="mt-4 border-t border-line pt-4">
            <p className="text-small font-semibold text-ink">{LONG_DAY.format(utc(picked))}</p>
            <ul className="mt-1 divide-y divide-line">
              {camps.map(o => (
                <li key={o.id} className="flex items-center gap-3 py-3">
                  <a href={`/camps/${o.slug || o.camp_id}`} className="min-w-0 flex-1 transition-colors duration-150 hover:text-muted">
                    <span className="block font-semibold">{o.name}</span>
                    <span className="block text-small text-muted">
                      {[o.city, o.state].filter(Boolean).join(', ')}
                      {o.has_time ? `, opens at ${clock(o.opens_at)}` : ', no time posted'}
                    </span>
                  </a>
                  <HeartButton campId={o.camp_id} campName={o.name} size="lg" />
                </li>
              ))}
            </ul>
            <Text variant="caption" tone="muted" className="mt-1">
              Tap the heart and we&rsquo;ll email you the day before, and when it opens.
            </Text>
          </div>
        )}
      </div>
    </div>
  )
}
