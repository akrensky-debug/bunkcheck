// Page views must never record an address that holds a private token. Reads the app's own routes,
// so a new token page is checked without anyone adding it here. Run: node scripts/page-path.test.mjs
import assert from 'node:assert/strict'
import { readdirSync } from 'node:fs'
import { join } from 'node:path'
import { createRequire } from 'node:module'

const { countedPath } = createRequire(import.meta.url)('../lib/page-path.js')
const app = new URL('../app', import.meta.url).pathname

function routes(dir, path = '') {
  return readdirSync(dir, { withFileTypes: true }).flatMap(e =>
    e.isDirectory() ? routes(join(dir, e.name), `${path}/${e.name}`) : e.name === 'page.tsx' ? [path || '/'] : [])
}

const all = routes(app)
const dynamic = all.filter(r => r.includes('['))
assert.ok(dynamic.some(r => r.includes('[token]')), 'expected to find token pages')
for (const route of dynamic) {
  const address = route.replace(/\[[^\]]+\]/g, 'Zk3-secret_token')
  const plain = route.replace(/\[[^\]]+\]/g, 'abc123')
  if (route === '/camps/[id]') continue
  assert.equal(countedPath(address), null, `${route} must not be recorded`)
  assert.equal(countedPath(plain), null, `${route} must not be recorded`)
}
for (const path of ['/kit', '/admin', '/ui', '/camps', '/camps/a/b', '/camps/a?token=b', '/share/x']) {
  assert.equal(countedPath(path), null, `${path} must not be recorded`)
}
assert.equal(countedPath('/'), '/')
assert.equal(countedPath('/search/'), '/search')
assert.equal(countedPath('/camps/camp-thayer'), '/camps/camp-thayer')
console.log(`page-path.test passed (${dynamic.length} dynamic routes)`)
