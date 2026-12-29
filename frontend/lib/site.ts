// Public contact details shown on the policy and support pages and in app listings.
export const COMPANY = 'PromptBridge LLC'
export const SUPPORT_EMAIL = process.env.NEXT_PUBLIC_SUPPORT_EMAIL || 'andrew@promptbridgeai.com'
export const POLICY_UPDATED = 'December 29, 2026'
// The privacy policy's own date: deletion (PR 246) and the contact address changed on this day.
export const PRIVACY_UPDATED = 'December 29, 2026'

// The public address. Canonical links, the sitemap and robots.txt point here whichever host served the page.
export const SITE_URL = 'https://www.bunkcheck.ai'

// The address parents paste into Claude (or any assistant that takes a remote MCP connector).
// next.config.js proxies /mcp to the API's /claude/mcp. Keep the www: the bare domain answers
// with a redirect, and a connector should not have to follow one.
export const CONNECTOR_URL = 'https://www.bunkcheck.ai/mcp'
