// Which pages count as a page view, and the path we record for each.
//
// This is a list of what to record, not of what to skip, because some addresses are keys:
// /share/{token}, /plan/{token}, /join/{token}, /alerts/{token}, /checks/{token},
// /inquiries/{token}, /owners/..., /dates/review/{token}. A page that isn't named here is never
// recorded, so a new token page is safe until someone adds it by mistake
// (scripts/page-path.test.mjs). Queries are never recorded. /kit and /admin are left out too.

const COUNTED = new Set([
  '/', '/waitlist', '/search', '/summer', '/registration-dates', '/registrations', '/household', '/activities',
  '/signin', '/connect', '/operators', '/operators/submit', '/operators/claim', '/ranking', '/support', '/privacy',
  '/terms',
])

/** The path to record for this address, or null when it must not be recorded.
 * @param {string} pathname
 * @returns {string | null} */
function countedPath(pathname) {
  const path = pathname.length > 1 ? pathname.replace(/\/+$/, '') : pathname
  if (COUNTED.has(path)) return path
  return /^\/camps\/[A-Za-z0-9-]+$/.test(path) ? path : null
}

module.exports = { countedPath }
