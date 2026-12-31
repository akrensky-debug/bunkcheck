// "Share this week": the words and link a parent shares for one week of a camp. Only the camp,
// the week and a link: never a name or anything about the family. Used by the camp page's share
// button (components/camp/ShareWeek.tsx) and the shared link's preview (app/camps/[id]/page.tsx).
import { SITE_URL } from '@/lib/site'

/** "July 12" for a week's first day. The date is a calendar day, so read it at noon UTC. */
export function weekLabel(day: string): string {
  return new Date(`${day}T12:00:00Z`).toLocaleDateString('en-US', { timeZone: 'UTC', month: 'long', day: 'numeric' })
}

/** The link a parent shares: the camp page, opened at that week. */
export function weekLink(campPath: string, day: string): string {
  return `${SITE_URL}${campPath}?week=${day}`
}

/** What the parent says when sharing. */
export function weekMessage(campName: string, day: string): string {
  return `I\u2019m interested in ${campName} the week of ${weekLabel(day)} on Bunkcheck. Anyone else going?`
}

/** A week from a shared link's ?week=: a real calendar day, YYYY-MM-DD, or null. */
export function sharedWeek(value: string | string[] | undefined | null): string | null {
  const day = Array.isArray(value) ? value[0] : value
  return day && /^20\d\d-\d\d-\d\d$/.test(day) && !Number.isNaN(Date.parse(`${day}T12:00:00Z`)) ? day : null
}
