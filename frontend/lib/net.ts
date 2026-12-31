// Every call a page makes to our API goes through here, so losing the connection reads the same
// everywhere. Browsers throw their own words for it ("Failed to fetch", "Load failed"), and pages
// show an error's message as it comes.
export const OFFLINE = 'We can\u2019t reach Bunkcheck right now. Check your connection and try again.'

export async function apiFetch(input: string, init?: RequestInit): Promise<Response> {
  try {
    return await fetch(input, init)
  } catch (e) {
    if (e instanceof DOMException && e.name === 'AbortError') throw e  // the page stopped it on purpose
    throw new Error(OFFLINE)
  }
}
