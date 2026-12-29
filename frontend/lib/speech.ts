// "Read answers aloud": the browser's own voice reads the assistant's replies. Off until the
// parent turns it on; the choice is kept in this browser only. Nothing leaves the device.

const KEY = 'bunkcheck.readAloud'

export const canSpeak = () => typeof window !== 'undefined' && 'speechSynthesis' in window

export function readAloudOn(): boolean {
  try { return canSpeak() && localStorage.getItem(KEY) === '1' } catch { return false }
}

export function setReadAloud(on: boolean) {
  try { localStorage.setItem(KEY, on ? '1' : '0') } catch { /* private window */ }
  if (!on) stopSpeaking()
}

/** Plain words for the ear: no markdown marks, no links, no long URLs. */
export function forSpeech(text: string): string {
  return text
    .replace(/\[([^\]]+)\]\([^)]+\)/g, '$1')
    .replace(/https?:\/\/\S+/g, '')
    .replace(/[*_#>`|]/g, '')
    .replace(/\s+/g, ' ')
    .trim()
}

// A warm, natural young woman's voice, the best each device has, most natural first: the
// "Natural" and "Online" voices on Edge and Windows, Apple's enhanced voices on iPhone and Mac,
// then Google's US voice in Chrome. Voice lists differ by device and load late, so look it up
// at speaking time.
const PREFERRED = [
  /jenny.*natural|aria.*natural|ava.*natural|michelle.*natural/i,
  /^(ava|samantha|allison|susan)\b.*(premium|enhanced)/i,
  /^(ava|samantha|allison)\b/i,
  /google us english/i,
  /jenny|aria|zira|female/i,
]

export function pickVoice(voices: SpeechSynthesisVoice[]): SpeechSynthesisVoice | null {
  const english = voices.filter(v => /^en(-|_)US/i.test(v.lang))
  for (const re of PREFERRED) {
    const hit = english.find(v => re.test(v.name))
    if (hit) return hit
  }
  return english[0] ?? null
}

export function speak(text: string) {
  if (!canSpeak()) return
  const words = forSpeech(text)
  if (!words) return
  window.speechSynthesis.cancel()
  const u = new SpeechSynthesisUtterance(words)
  u.lang = 'en-US'
  const voice = pickVoice(window.speechSynthesis.getVoices())
  if (voice) u.voice = voice
  u.rate = 1.0
  u.pitch = 1.08   // a touch brighter than the default, still natural
  window.speechSynthesis.speak(u)
}

export function stopSpeaking() {
  if (canSpeak()) window.speechSynthesis.cancel()
}
