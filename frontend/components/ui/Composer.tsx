'use client'

import { useEffect, useRef, useState, type FormEvent } from 'react'
import { cx } from './cx'
import { Icon } from './Icon'

/**
 * The chat input: a large white field with a round navy send button. Enter sends,
 * Shift+Enter adds a line. `size="hero"` is the big empty-state version.
 * `voice` adds a microphone where the browser can turn speech into text (Chrome, Edge, Safari):
 * what the parent says is typed into the box, to read over and send. Nothing is sent by talking.
 */

// The browser's own speech recognition. Not in TypeScript's DOM types yet, so typed loosely.
type Recognition = {
  lang: string; interimResults: boolean; continuous: boolean
  onresult: ((e: { results: ArrayLike<ArrayLike<{ transcript: string }> & { isFinal: boolean }> }) => void) | null
  onend: (() => void) | null; onerror: ((e: { error: string }) => void) | null
  start: () => void; stop: () => void
}
function recognizer(): Recognition | null {
  if (typeof window === 'undefined') return null
  const w = window as unknown as { SpeechRecognition?: new () => Recognition; webkitSpeechRecognition?: new () => Recognition }
  const R = w.SpeechRecognition || w.webkitSpeechRecognition
  return R ? new R() : null
}
export function Composer({ value, onChange, onSubmit, placeholder, disabled = false, canSend = true, busy = false, size = 'dock', autoFocus, label = 'Message', voice = false, onTalk }: {
  value: string
  onChange: (v: string) => void
  onSubmit: () => void
  placeholder?: string
  /** Disables sending (and the field). */
  disabled?: boolean
  /** Whether the send button is active (e.g. a family has loaded). */
  canSend?: boolean
  busy?: boolean
  size?: 'hero' | 'dock'
  autoFocus?: boolean
  label?: string
  /** Offer a microphone where the browser supports speech to text. */
  voice?: boolean
  /** Called when the parent starts talking. */
  onTalk?: () => void
}) {
  const ref = useRef<HTMLTextAreaElement>(null)
  const rec = useRef<Recognition | null>(null)
  const [canTalk, setCanTalk] = useState(false)
  const [listening, setListening] = useState(false)
  const [heard, setHeard] = useState('')

  useEffect(() => { setCanTalk(voice && !!recognizer()) }, [voice])
  useEffect(() => () => rec.current?.stop(), [])

  function talk() {
    if (listening) { rec.current?.stop(); return }
    const r = recognizer()
    if (!r) return
    const before = value.trim()
    r.lang = 'en-US'
    r.interimResults = true
    r.continuous = false
    r.onresult = e => {
      const said = Array.from(e.results).map(x => x[0].transcript).join(' ').trim()
      onChange(before ? `${before} ${said}` : said)
    }
    r.onerror = e => setHeard(e.error === 'not-allowed' ? 'The microphone is off for this site. Type instead, or allow it in your browser.' : 'Didn\u2019t catch that. Try again or type it.')
    r.onend = () => { setListening(false); ref.current?.focus() }
    rec.current = r
    setHeard('')
    setListening(true)
    onTalk?.()
    r.start()
  }

  // Grow with the text, up to about six lines.
  useEffect(() => {
    const el = ref.current
    if (!el) return
    el.style.height = 'auto'
    el.style.height = `${Math.min(el.scrollHeight, 180)}px`
  }, [value])

  const ready = canSend && !busy && !disabled && value.trim().length > 0

  function submit(e: FormEvent) {
    e.preventDefault()
    if (ready) onSubmit()
  }

  const hero = size === 'hero'
  return (
    <>
    <form
      onSubmit={submit}
      className={cx(
        'flex w-full items-end gap-2 border border-line bg-surface shadow-soft transition-colors duration-150 focus-within:border-ink',
        // Concentric corners: outer radius = send button radius + padding + 1px border, so the
        // round button sits in the corner instead of being rounder than it (24+8+1, 20+6+1).
        hero ? 'rounded-[33px] p-2 pl-5' : 'rounded-[27px] p-1.5 pl-4',
      )}
    >
      <textarea
        ref={ref}
        value={value}
        onChange={e => onChange(e.target.value)}
        onKeyDown={e => {
          if (e.key !== 'Enter' || e.shiftKey) return
          e.preventDefault()
          // Enter that confirms an IME candidate (Japanese, Chinese, Korean) must not send.
          // Safari clears isComposing before this keydown arrives, so check keyCode 229 too.
          if (e.nativeEvent.isComposing || e.keyCode === 229) return
          if (ready) onSubmit()
        }}
        rows={1}
        aria-label={label}
        autoFocus={autoFocus}
        disabled={disabled}
        placeholder={placeholder}
        className={cx(
          'flex-1 resize-none self-center bg-transparent text-ink placeholder:text-muted outline-none',
          hero ? 'py-3 text-body sm:text-lead' : 'py-2 text-body',
        )}
      />
      {canTalk && (
        <button
          type="button"
          onClick={talk}
          disabled={disabled}
          aria-pressed={listening}
          aria-label={listening ? 'Stop listening' : 'Talk instead of typing'}
          title={listening ? 'Listening\u2026 tap to stop' : 'Talk'}
          className={cx(
            'press inline-flex shrink-0 items-center justify-center rounded-pill border transition-colors duration-150 disabled:opacity-30',
            listening ? 'border-ink bg-ink text-surface' : 'border-line bg-surface text-ink hover:border-ink',
            hero ? 'h-12 w-12' : 'h-10 w-10',
          )}
        >
          <Icon name="mic" size={hero ? 20 : 16} />
        </button>
      )}
      <button
        type="submit"
        disabled={!ready}
        aria-label={busy ? 'Working' : 'Send'}
        className={cx(
          'press inline-flex shrink-0 items-center justify-center rounded-pill bg-accent text-accent-ink transition-colors duration-150 hover:bg-accent-hover active:bg-accent-hover disabled:opacity-30',
          hero ? 'h-12 w-12' : 'h-10 w-10',
        )}
      >
        <Icon name="arrow-up" size={hero ? 20 : 16} />
      </button>
    </form>
    {heard && <p role="status" className="mt-2 text-small text-muted">{heard}</p>}
    </>
  )
}
