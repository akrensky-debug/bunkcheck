// Which hosts show the hand-raiser page in place of the parent app.
//
// Today www.bunkcheck.ai shows the hand-raiser. The whole app runs at the project's own Vercel
// address, frontend-camp-finder.vercel.app, and on every Vercel preview. dev.bunkcheck.ai will do
// the same once that domain is added. To open the app on www, set NEXT_PUBLIC_HANDRAISER_HOSTS=none in Vercel
// and redeploy. Nothing else changes. See docs/DEPLOY.md.
//
// "Keep the plumbing": on a hand-raiser host, only the parent app's own pages are replaced.
// Camp pages, the links we have already emailed to camps and parents (/owners, /alerts, /checks,
// /share, /inquiries, /join), the for-camps pages, /connect, /mcp and the legal pages keep
// working.

// Rhode Island is open (22 December 2026). On a hand-raiser host the home page is still the waiting
// list, with a way in for Rhode Island, and the planner's own pages work. It is a door, not a wall:
// the app doesn't check where a parent lives. The assistant (at "/"), year-round activities and
// /admin stay closed there. To close the planner again, set NEXT_PUBLIC_PLANNER_OPEN=off in Vercel
// and redeploy.

const list = (value: string | undefined, fallback: string) =>
  (value ?? fallback).split(',').map(h => h.trim().toLowerCase()).filter(h => h && h !== 'none')

export const HANDRAISER_HOSTS = list(process.env.NEXT_PUBLIC_HANDRAISER_HOSTS, 'www.bunkcheck.ai,bunkcheck.ai')

// Hosts search engines should leave alone.
export const NOINDEX_HOSTS = list(process.env.NEXT_PUBLIC_NOINDEX_HOSTS, 'frontend-camp-finder.vercel.app,dev.bunkcheck.ai')

export const PLANNER_OPEN = (process.env.NEXT_PUBLIC_PLANNER_OPEN ?? 'on').trim().toLowerCase() !== 'off'

// The planner. /kit is in it because Sign out, Download and Delete my family live there: a parent
// who can sign in has to be able to leave.
const PLANNER = ['/summer', '/search', '/signin', '/household', '/kit', '/registrations']

// The parent app. Each entry covers the path itself and anything under it.
// /admin stays on the app's own address.
const GATED = [...(PLANNER_OPEN ? [] : PLANNER), '/activities', '/admin']

export function isGated(pathname: string): boolean {
  return pathname === '/' || GATED.some(p => pathname === p || pathname.startsWith(p + '/'))
}

export const HAND_RAISER_PATH = '/waitlist'
