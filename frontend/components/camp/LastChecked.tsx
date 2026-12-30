import type { LastChecked as Check } from '@/lib/alerts'
import { TextLink, cx } from '@/components/ui'

const WHEN = new Intl.DateTimeFormat('en-US', {
  month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit', timeZone: 'America/New_York',
})
const DAY = new Intl.DateTimeFormat('en-US', { month: 'short', day: 'numeric', timeZone: 'UTC' })

/** "Dec 8, 11:08 a.m." Eastern, or "Dec 3" when only the day is on record. */
export function lastCheckedWhen(c: Check) {
  if (!c.has_time) return DAY.format(new Date(`${c.at}T12:00:00Z`))
  return WHEN.format(new Date(c.at)).replace(/\s?AM$/, ' a.m.').replace(/\s?PM$/, ' p.m.')
}

/** The page as a parent reads an address: no https://, no www., no trailing slash. */
export function pageLabel(url: string) {
  return url.replace(/^https?:\/\//, '').replace(/^www\./, '').replace(/\/$/, '')
}

/**
 * "Last checked Dec 8, 11:08 a.m. · tenacrecds.org/summer-programs". The link opens the page we
 * read. Leave it out (link={false}) where the whole row is already a link.
 */
export function LastChecked({ check, link = true, className }: { check: Check; link?: boolean; className?: string }) {
  return (
    <p className={cx('text-small text-muted', className)}>
      Last checked {lastCheckedWhen(check)}
      {link && check.url && (
        <>
          <span aria-hidden="true"> · </span>
          <TextLink href={check.url} tone="muted" className="hit break-all underline underline-offset-4">{pageLabel(check.url)}</TextLink>
        </>
      )}
    </p>
  )
}
