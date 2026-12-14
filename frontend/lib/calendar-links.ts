// Subscribe links for one calendar feed (GitHub issue 204). Subscribe-only by decision (3 December
// 2026): we never read or write a parent's calendar.
//
// Google: calendar.google.com/calendar/r?cid=<webcal link>. Google's help (answer 37100) says
//   changes can take up to 24 hours to show, and that subscribing works from a computer's
//   browser, not the Google Calendar phone apps.
// Apple: the webcal: link opens Apple Calendar (and most desktop calendar apps).
// Outlook: outlook.live.com's addfromweb page opens "Subscribe from web" filled in. Microsoft
//   doesn't document it; it's what the common add-to-calendar widgets use.

export type CalendarApp = 'google' | 'apple' | 'outlook'

export const CALENDAR_LABEL: Record<CalendarApp, string> = {
  google: 'Google Calendar',
  apple: 'Apple Calendar',
  outlook: 'Outlook',
}

export function webcalUrl(feed: string): string {
  return feed.replace(/^https?:/, 'webcal:')
}

export function calendarLinks(feed: string, name: string): Record<CalendarApp, string> {
  const webcal = webcalUrl(feed)
  return {
    google: `https://calendar.google.com/calendar/r?cid=${encodeURIComponent(webcal)}`,
    apple: webcal,
    outlook: `https://outlook.live.com/calendar/0/addfromweb?url=${encodeURIComponent(webcal)}&name=${encodeURIComponent(name)}`,
  }
}

export type Device = 'iphone' | 'android' | 'other'

export function deviceFrom(userAgent: string): Device {
  if (/iPhone|iPad|iPod/.test(userAgent)) return 'iphone'
  if (/Android/.test(userAgent)) return 'android'
  return 'other'
}

/** A phone's own calendar first; Google first everywhere else. */
export function calendarOrder(device: Device): CalendarApp[] {
  if (device === 'iphone') return ['apple', 'google', 'outlook']
  return ['google', 'apple', 'outlook']
}
