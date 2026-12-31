#!/usr/bin/env node
// The palette's guard, read from the tokens in app/globals.css.
// 1. WCAG contrast for every status, text and kid color pair.
// 2. Distance between colors that mean different things, in normal vision and in the three kinds
//    of color blindness at full strength (Machado et al. 2009), measured in OKLab x 100.
// 3. No two roles share a color unless one is a named alias.
// Text needs 4.5:1 (1.4.3). Shapes, edges and strip segments need 3:1 against what they sit
// on (1.4.11). Runs in `npm run check:ui`; prints every pair and fails on any below its bar.
import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'

const root = join(fileURLToPath(import.meta.url), '..', '..')
const css = readFileSync(join(root, 'app', 'globals.css'), 'utf8')

// --name: R G B;  or  --name: var(--other);
const raw = {}
for (const m of css.matchAll(/--([\w-]+):\s*([^;]+);/g)) raw[m[1]] = m[2].replace(/\/\*.*?\*\//g, '').trim()
function rgb(name, seen = new Set()) {
  const v = raw[name]
  if (v == null) throw new Error(`No token --${name} in app/globals.css`)
  const alias = v.match(/^var\(--([\w-]+)\)$/)
  if (alias) {
    if (seen.has(name)) throw new Error(`Token loop at --${name}`)
    seen.add(name)
    return rgb(alias[1], seen)
  }
  const parts = v.split(/\s+/).map(Number)
  if (parts.length !== 3 || parts.some(Number.isNaN)) throw new Error(`--${name} is not "R G B": ${v}`)
  return parts
}

const lum = c => {
  const [r, g, b] = c.map(v => v / 255).map(v => (v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4))
  return 0.2126 * r + 0.7152 * g + 0.0722 * b
}
const ratio = (a, b) => {
  const [hi, lo] = [lum(a), lum(b)].sort((x, y) => y - x)
  return (hi + 0.05) / (lo + 0.05)
}
const hex = c => '#' + c.map(n => n.toString(16).padStart(2, '0')).join('').toUpperCase()

const PAGES = ['bg', 'surface', 'tint']
const TONES = [
  // [tone, foreground token, its soft fill]
  ['needs', 'ink', 'highlight'],
  ['go', 'go', 'go-soft'],
  ['caution', 'caution', 'caution-soft'],
  ['stop', 'stop', 'stop-soft'],
  ['neutral', 'muted', 'tint'],
]

const checks = []
for (const [tone, fg, soft] of TONES) {
  // Text: StatusMark labels on the page, on white, on a hover wash, and on the tone's own fill.
  for (const bg of [...new Set([...PAGES, soft])]) checks.push({ kind: 'text', tone, fg, bg, min: 4.5 })
  // Marks: StatusDot shapes, the left edge on a calendar cell, the strip segment's dot and bar.
  for (const bg of [...new Set([...PAGES, soft])]) checks.push({ kind: 'mark', tone, fg, bg, min: 3 })
}
// The check knocked out of the filled go disc.
checks.push({ kind: 'mark', tone: 'go', fg: 'surface', bg: 'go', min: 3 })
// Every number and word on the page, and on yellow.
for (const bg of PAGES) checks.push({ kind: 'text', tone: 'body', fg: 'ink', bg, min: 4.5 })
checks.push({ kind: 'text', tone: 'body', fg: 'muted', bg: 'highlight', min: 4.5 })
// Kid colors are dots and edges.
const KIDS = [1, 2, 3, 4, 5].map(n => `series-${n}`)
for (const k of KIDS) for (const bg of PAGES) checks.push({ kind: 'mark', tone: 'kid', fg: k, bg, min: 3 })
// The trust alias must stay the go green.
if (hex(rgb('checked')) !== hex(rgb('go'))) checks.push({ kind: 'alias', tone: 'go', fg: 'checked', bg: 'go', min: Infinity })

let failed = 0
const rows = checks.map(c => {
  const r = c.min === Infinity ? 0 : ratio(rgb(c.fg), rgb(c.bg))
  const ok = r >= c.min
  if (!ok) failed++
  return [ok ? 'ok  ' : 'FAIL', c.kind.padEnd(5), c.tone.padEnd(8),
    `${c.fg} ${hex(rgb(c.fg))}`.padEnd(24), `on ${c.bg} ${hex(rgb(c.bg))}`.padEnd(27),
    `${r.toFixed(2)}:1`.padStart(8), `(min ${c.min})`].join(' ')
})

// --- Color-blind distance --------------------------------------------------------------------
const VISION = {
  normal: [[1, 0, 0], [0, 1, 0], [0, 0, 1]],
  protan: [[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216], [-0.003882, -0.048116, 1.051998]],
  deutan: [[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413], [-0.01182, 0.04294, 0.968881]],
  tritan: [[1.255528, -0.076749, -0.178779], [-0.078411, 0.930809, 0.147602], [0.004733, 0.691367, 0.3039]],
}
const linear = c => c.map(v => v / 255).map(v => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4))
const seen = (c, m) => m.map(r => Math.min(1, Math.max(0, r[0] * c[0] + r[1] * c[1] + r[2] * c[2])))
const oklab = ([r, g, b]) => {
  const l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b)
  const m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b)
  const s = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b)
  return [0.2104542553 * l + 0.793617785 * m - 0.0040720468 * s,
    1.9779984951 * l - 2.428592205 * m + 0.4505937099 * s,
    0.0259040371 * l + 0.7827717662 * m - 0.808675766 * s]
}
const distance = (a, b, m) => {
  const [x, y] = [a, b].map(n => oklab(seen(linear(rgb(n)), m)))
  return 100 * Math.hypot(...x.map((v, i) => v - y[i]))
}
const pairs = (list, min) => list.flatMap((a, i) => list.slice(i + 1).map(b => [a, b, min]))
const STATUS = ['go', 'caution', 'stop']
const APART = [
  ...pairs(['highlight', ...STATUS, 'ink'], 8),
  // A neutral mark is a dash, unlike any other shape, so its gray may sit closer.
  ...STATUS.map(s => [s, 'muted', 5]),
  ...pairs(KIDS, 12),
  ...KIDS.slice(1).flatMap(k => [...STATUS, 'highlight'].map(s => [k, s, 8])),
]
for (const [a, b, min] of APART) {
  const by = Object.entries(VISION).map(([name, m]) => [name, distance(a, b, m)]).sort((x, y) => x[1] - y[1])
  const [name, d] = by[0]
  const ok = d >= min
  if (!ok) failed++
  rows.push([ok ? 'ok  ' : 'FAIL', 'apart', `${a} ${hex(rgb(a))}`.padEnd(20), `vs ${b} ${hex(rgb(b))}`.padEnd(24),
    `${d.toFixed(1)} in ${name}`.padStart(16), `(min ${min})`].join(' '))
}

// --- One color, one role ---------------------------------------------------------------------
// Navy is on purpose the text, the main button, the focus ring and the first kid.
const SHARED = new Set(['accent', 'focus', 'series-1'])
const owner = {}
for (const [name, v] of Object.entries(raw)) {
  if (!/^\d+ \d+ \d+$/.test(v) || SHARED.has(name) || name === 'accent-ink') continue
  if (owner[v]) { failed++; rows.push(`FAIL same  --${name} is the same color as --${owner[v]}; use one role, or make it var(--${owner[v]})`) }
  owner[v] = name
}
console.log(rows.join('\n'))
if (failed) {
  console.error(`\ncheck:contrast found ${failed} problem${failed === 1 ? '' : 's'}.`)
  process.exit(1)
}
console.log(`check:contrast passed (${checks.length} contrast pairs, ${APART.length} color-blind pairs)`)
