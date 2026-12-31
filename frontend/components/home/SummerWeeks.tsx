import type { FirstLook, LookCamp, LookKid, LookWeek } from '@/lib/first-look'
import { cx, Meta, NEEDS_FILL } from '@/components/ui'

const day = (iso: string, opts: Intl.DateTimeFormatOptions = { month: 'short', day: 'numeric' }) =>
  new Date(iso.slice(0, 10) + 'T00:00:00Z').toLocaleDateString('en-US', { ...opts, timeZone: 'UTC' })
const dollars = (n: number) => '$' + Math.round(n).toLocaleString('en-US')
const list = (parts: string[]) => parts.length < 3 ? parts.join(' and ') : parts.slice(0, -1).join(', ') + ' and ' + parts[parts.length - 1]

/** Kids in the same camp share a line, and so do kids whose week is open. */
function groups(week: LookWeek) {
  const out: Array<{ kids: number[]; camp: LookCamp | null; first: LookKid }> = []
  week.kids.forEach((k, i) => {
    const same = out.find(g => (g.camp?.camp_id ?? null) === (k.camp?.camp_id ?? null))
    if (same) same.kids.push(i)
    else out.push({ kids: [i], camp: k.camp, first: k })
  })
  return out
}

/**
 * The summer, one line a week: the date, the camp, the town, the price. No boxes and no legend.
 * Color goes only on a week with no camp yet, because that's the one a parent has to deal with.
 * No total and no count of open weeks: we picked these camps, the parent hasn't. The planner at
 * /summer adds up the ones they choose.
 */
export function SummerWeeks({ look, kids, busy = false }: {
  look: FirstLook
  /** What to call each kid, in the order of the ages asked for: "Maya", "Your 6-year-old". Empty for any age. */
  kids: string[]
  busy?: boolean
}) {
  const everyone = kids.length === 2 ? 'Both kids' : `All ${kids.length} kids`
  return (
    <div className={cx('transition-opacity duration-150', busy && 'opacity-50')} aria-busy={busy}>
      <ol className="divide-y divide-line">
        {look.weeks.map(w => {
          const rows = groups(w)
          return (
            <li key={w.week_of} className="flex gap-4 py-3">
              <p className="w-14 shrink-0 tabular-nums text-muted">{day(w.week_of)}</p>
              <div className="min-w-0 flex-1 space-y-2">
                {rows.map((g, i) => {
                  const who = kids.length > 1 ? (g.kids.length === kids.length ? everyone : list(g.kids.map(k => kids[k]))) : null
                  if (!g.camp) {
                    const n = g.first.ran_last_year
                    return (
                      <div key={i} className={cx('-mx-2 rounded-sm px-2 py-1', NEEDS_FILL)}>
                        <p className="font-semibold text-ink">{who ? `Nothing yet for ${who === everyone ? 'the kids' : who.replace(/^Your/, 'your')}` : 'Nothing yet'}</p>
                        <p className="text-small text-ink">
                          {n > 0 ? `${n} nearby ran this week last summer. New dates aren\u2019t out yet.` : 'No camp nearby has posted this week.'}
                        </p>
                      </div>
                    )
                  }
                  const c = g.camp
                  return (
                    <div key={i} className="flex items-baseline justify-between gap-4">
                      <div className="min-w-0">
                        <a href={`/camps/${c.slug || c.camp_id}`} className="font-semibold text-ink underline decoration-transparent underline-offset-4 transition-colors duration-150 hover:decoration-line">{c.name}</a>
                        <Meta parts={[who, c.city, c.price == null && c.price_label]} />
                      </div>
                      {c.price != null && (
                        <p className="shrink-0 tabular-nums text-ink">
                          {c.price === 0 ? 'Free' : dollars(c.price)}{g.kids.length > 1 && c.price > 0 && <span className="text-small text-muted"> each</span>}
                        </p>
                      )}
                    </div>
                  )
                })}
              </div>
            </li>
          )
        })}
      </ol>
      <p className="text-small text-muted">
        Dates and prices come from each camp&rsquo;s website{look.updated_from && look.updated_to && (
          <>, last updated {look.updated_from === look.updated_to
            ? day(look.updated_to, { month: 'long', day: 'numeric' })
            : `${day(look.updated_from)} to ${day(look.updated_to)}`}</>
        )}.
      </p>
    </div>
  )
}
