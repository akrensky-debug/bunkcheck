// What a crawler that runs no scripts reads on a camp page. Starts the built site (npm run build with
// NEXT_PUBLIC_API_URL=http://localhost:8000) against a stand-in API. Run: node scripts/camp-html.test.mjs
import assert from 'node:assert/strict'
import { spawn } from 'node:child_process'
import { rmSync } from 'node:fs'
import { createServer } from 'node:http'

const camp = {
  id: 'aaaaaaaa-0000-0000-0000-000000000001', slug: 'riverside', name: 'Riverside Camp', city: 'Providence', state: 'RI',
  camp_type: 'day', age_min: 5, age_max: 12, price_per_week: 1450, verification_status: 'unverified', season_year: 2027,
  description_short: 'Boats and crafts by the river.', activities: ['kayaking'], last_updated_date: '2026-12-01T00:00:00Z',
  trust_summary: { verification_status: 'unverified', fields_verified: [], fields_missing: [], accreditation: { status: 'unknown', source: null } },
  license: { state: 'CT', number: 'YCYC.00055', expires: '2027-06-30' }, extended_care: null, transportation: true, fees: [{ name: 'Registration fee', amount: 1050, per: 'once', required: true }],
  sessions: [
    { id: 's1', name: 'Week 1', start_date: '2027-07-05', end_date: '2027-07-09', price: 1450, availability: 'open' },
    { id: 's2', name: 'Week 2', start_date: '2027-07-12', end_date: '2027-07-16', price: 1500, availability: 'full' },
  ],
}
const api = createServer((req, res) => {
  const found = req.url === '/api/v1/camps/riverside'
  res.writeHead(found ? 200 : req.url === '/api/v1/camps/broken' ? 500 : 404, { 'Content-Type': 'application/json' })
  res.end(JSON.stringify(found ? camp : {}))
}).listen(8000)
const PORT = 3123
rmSync('.next/cache/fetch-cache', { recursive: true, force: true }) // a copy of the camp from an earlier run
const site = spawn('node', ['node_modules/next/dist/bin/next', 'start', '-p', String(PORT)], { stdio: 'ignore' })
const page = async path => {
  const res = await fetch(`http://localhost:${PORT}${path}`)
  const html = await res.text()
  // What a reader sees: no scripts, no tags, no React comment markers.
  return { status: res.status, text: html.replace(/<script[\s\S]*?<\/script>/g, '').replace(/<!--.*?-->/g, '').replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ') }
}
try {
  for (let i = 0; ; i++) {
    try { await page('/terms'); break } catch (e) { if (i > 60) throw e; await new Promise(r => setTimeout(r, 500)) }
  }
  const { status, text } = await page('/camps/riverside')
  assert.equal(status, 200)
  for (const fact of ['Riverside Camp', 'Providence, RI', '$1450 a week', 'Boats and crafts by the river.', 'Week 1', 'Jul 5',
    'Jul 16, 2027', '$1,500', 'Kayaking', 'Registration fee', '$1,050', 'Last updated Dec 2026',
    'Licensed by the State of Connecticut', 'YCYC.00055', 'June 30, 2027']) {
    assert.ok(text.includes(fact), `the camp page's HTML is missing: ${fact}`)
  }
  // The registration date is looked up in the browser. Before that the page must not claim there isn't one.
  assert.ok(!text.includes('posted when') && !text.includes('not posted yet'), 'the HTML says a date is not posted before looking')
  assert.equal((await page('/camps/no-such-camp')).status, 404)
  const broken = await page('/camps/broken')
  assert.equal(broken.status, 200, 'an API error is not a missing camp')
  assert.ok(!broken.text.includes('Camp not found'))
  console.log('camp-html.test passed')
} finally {
  site.kill(); api.close(); api.closeAllConnections()
}
