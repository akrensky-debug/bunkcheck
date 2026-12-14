'use client'

import { useEffect, useState } from 'react'
import { Button, Text } from '@/components/ui'
import { Events } from '@/lib/analytics'
import { CALENDAR_LABEL, calendarLinks, calendarOrder, deviceFrom, type Device } from '@/lib/calendar-links'

/** One "Add to your calendar" control for every calendar feed (GitHub issue 204): Google, Apple,
 *  Outlook and the link itself, with this phone's own calendar first, and an honest line on
 *  how soon changes show up. */
export function AddToCalendar({ feed, name, privateLink = false, compact = false, track = false }: {
  /** The feed's https address. */
  feed: string
  /** The calendar's name, where the app asks for one. */
  name: string
  /** Say "private link" on the copy button, for a family's own feed. */
  privateLink?: boolean
  /** Smaller buttons, for a panel. */
  compact?: boolean
  /** Count subscriptions in analytics. */
  track?: boolean
}) {
  // Read after the first render, so the server and the browser draw the same buttons first.
  const [device, setDevice] = useState<Device>('other')
  useEffect(() => { setDevice(deviceFrom(navigator.userAgent)) }, [])
  const [copied, setCopied] = useState(false)
  const links = calendarLinks(feed, name)
  const size = compact ? 'sm' : 'md'
  const counted = (how: string) => () => { if (track) Events.calendarSubscribed(how) }

  return (
    <div className="space-y-2">
      <div role="group" aria-label="Add to your calendar" className="flex flex-wrap items-center gap-2">
        {calendarOrder(device).map((app, i) => (
          <Button
            key={app}
            href={links[app]}
            external={app !== 'apple'}
            variant={i === 0 ? 'primary' : 'secondary'}
            size={size}
            onClick={counted(app === 'apple' ? 'webcal' : app)}
          >
            {CALENDAR_LABEL[app]}
          </Button>
        ))}
        <Button
          variant="quiet"
          size={size}
          onClick={() => { navigator.clipboard?.writeText(feed); setCopied(true); counted('copy')() }}
        >
          {copied ? 'Link copied' : privateLink ? 'Copy private link' : 'Copy link'}
        </Button>
      </div>
      <Text variant="small" tone="muted">
        Calendars check for changes on their own schedule. Google says new events can take up to a day to show.
        {device !== 'other' && ' Google adds a calendar from a computer, not from its phone app.'}
      </Text>
    </div>
  )
}
