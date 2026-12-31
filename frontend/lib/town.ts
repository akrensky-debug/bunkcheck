// The last town this parent searched, so a camp page can say how far it is. It stays in this
// browser: only the town's name goes to the API, to work out the miles, and nothing keeps it.
const KEY = 'bunkcheck.town'

export function lastTown(): string | null {
  try { return window.localStorage.getItem(KEY) } catch { return null }
}

export function rememberTown(town: string) {
  try { window.localStorage.setItem(KEY, town) } catch { /* private window */ }
}
