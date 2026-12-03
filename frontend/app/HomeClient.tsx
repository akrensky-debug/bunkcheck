'use client'

import { useEffect, useRef, useState } from 'react'
import { useRouter } from 'next/navigation'
import { Events, captureAssistantArrival, track } from '@/lib/analytics'
import {
  ChatRefused, kidDetail, loadFamily, resetCalendarLink, streamChat,
  type AgentEvent, type Family, type UIData,
} from '@/lib/agent'
import { AgentBlock, AgentText, CalendarList } from '@/components/agent/AgentBlocks'
import { WeekView } from '@/components/agent/ActivityBlocks'
import { getFamilyWeek, type FamilyWeek } from '@/lib/activities'
import { Landing, Starters, useRotatingExample } from '@/components/home/Landing'
import FirstVisit from '@/components/home/FirstVisit'
import { Button, Composer, IconButton, cx } from '@/components/ui'
import { canSpeak, readAloudOn, setReadAloud, speak, stopSpeaking } from '@/lib/speech'

type Part =
  | { kind: 'text'; text: string }
  | { kind: 'ui'; data: UIData }

interface Message {
  role: 'user' | 'assistant'
  parts: Part[]
  status?: string   // current tool label while the turn is running
  error?: string
}

/** What the side column has to show. Empty sections are not rendered at all. */
function hasProfile(f: Family | null) {
  return !!(f && (f.profile.kids?.length || f.profile.home_location))
}

export default function AgentHome({ near = null }: { near?: { lat: number; lng: number } | null }) {
  const [family, setFamily] = useState<Family | null>(null)
  const [familyError, setFamilyError] = useState(false)
  const [messages, setMessages] = useState<Message[]>([])
  const [conversationId, setConversationId] = useState<string | null>(null)
  const [input, setInput] = useState('')
  const [busy, setBusy] = useState(false)
  const [panelOpen, setPanelOpen] = useState(false)
  const [inBox, setInBox] = useState(false)
  const example = useRotatingExample(inBox)
  const lastAskRef = useRef<HTMLDivElement>(null)
  const [aloud, setAloud] = useState(false)
  const [speechOk, setSpeechOk] = useState(false)
  const wasBusy = useRef(false)

  useEffect(() => { setSpeechOk(canSpeak()); setAloud(readAloudOn()) }, [])

  // When an answer finishes and "Read answers aloud" is on, read its words.
  useEffect(() => {
    if (wasBusy.current && !busy && aloud) {
      const last = messages[messages.length - 1]
      if (last?.role === 'assistant' && !last.error) {
        speak(last.parts.filter(p => p.kind === 'text').map(p => (p as { text: string }).text).join(' '))
      }
    }
    wasBusy.current = busy
  }, [busy, aloud, messages])

  function toggleAloud() {
    const next = !aloud
    setAloud(next)
    setReadAloud(next)
    if (!next) stopSpeaking()
  }
  const router = useRouter()

  useEffect(() => {
    loadFamily()
      .then(f => {
        // Caregivers and viewers see their jobs and the calendar, not the planning chat.
        if (f.role === 'caregiver' || f.role === 'viewer') router.replace('/household')
        else setFamily(f)
      })
      .catch(() => setFamilyError(true))
    // Arriving from ChatGPT or another assistant: pre-fill what the parent was asking for.
    const params = new URLSearchParams(window.location.search)
    const q = params.get('q')
    if (q) setInput(q.slice(0, 1000))
    captureAssistantArrival(params, !!q)
  }, [])

  // When the parent sends a message, bring it to the top of the view, once. The answer then grows
  // below it and the page stays put, so she reads from her question down. It used to follow the
  // answer to the bottom, which left the camp cards scrolled out of sight above.
  // The count changes only when a message is sent (or the chat is cleared), never while one streams.
  useEffect(() => {
    if (!messages.length) return
    const reduce = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches
    lastAskRef.current?.scrollIntoView({ behavior: reduce ? 'auto' : 'smooth', block: 'start' })
  }, [messages.length])

  function updateLast(fn: (m: Message) => Message) {
    setMessages(prev => [...prev.slice(0, -1), fn(prev[prev.length - 1])])
  }

  function handleEvent(e: AgentEvent) {
    switch (e.type) {
      case 'conversation':
        setConversationId(e.id)
        break
      case 'text':
        updateLast(m => {
          const parts = [...m.parts]
          const last = parts[parts.length - 1]
          if (last?.kind === 'text') parts[parts.length - 1] = { kind: 'text', text: last.text + e.text }
          else parts.push({ kind: 'text', text: e.text })
          return { ...m, parts, status: undefined }
        })
        break
      case 'tool_start':
        updateLast(m => ({ ...m, status: e.label }))
        break
      case 'ui':
        if (e.data.type === 'profile') {
          const profile = e.data.profile
          setFamily(f => (f ? { ...f, profile } : f))
        } else if (e.data.type === 'calendar' || e.data.type === 'week') {
          const events = e.data.events
          setFamily(f => (f ? { ...f, events } : f))
        }
        updateLast(m => ({ ...m, parts: [...m.parts, { kind: 'ui', data: e.data }] }))
        break
      case 'error':
        updateLast(m => ({ ...m, error: e.message, status: undefined }))
        break
      case 'done':
        updateLast(m => ({ ...m, status: undefined }))
        break
    }
  }

  async function send(text: string) {
    const message = text.trim()
    if (!message || busy || !family) return
    setInput('')
    setBusy(true)
    setMessages(prev => [
      ...prev,
      { role: 'user', parts: [{ kind: 'text', text: message }] },
      { role: 'assistant', parts: [], status: 'Thinking' },
    ])
    track('agent_message_sent', { conversation_id: conversationId, first: !conversationId })
    try {
      await streamChat({ family_id: family.id, conversation_id: conversationId, message }, handleEvent)
    } catch (e) {
      const error = e instanceof ChatRefused && [429, 503].includes(e.status) ? e.message : 'We lost the connection. Try sending that again.'
      updateLast(m => ({ ...m, error, status: undefined }))
    } finally {
      setBusy(false)
    }
  }

  function newConversation() {
    setMessages([])
    setConversationId(null)
  }

  const empty = messages.length === 0
  const side = !!family && (hasProfile(family) || family.events.length > 0)

  return (
    <div className="mx-auto flex max-w-wide gap-16 px-4 sm:px-6">
      {/* Conversation */}
      <section className="flex min-h-page min-w-0 flex-1 flex-col">
        {(side || !empty) && (
          <div className={cx('flex items-center justify-between gap-4 pt-4', side && 'lg:hidden')}>
            {side ? (
              <Button variant="link" size="sm" onClick={() => setPanelOpen(o => !o)} aria-expanded={panelOpen}>
                {panelOpen ? 'Hide your family' : 'Your family and calendar'}
              </Button>
            ) : <span />}
            {!empty && <Button variant="quiet" size="sm" onClick={newConversation}>New chat</Button>}
          </div>
        )}
        {panelOpen && side && family && (
          <div className="mt-4 border-b border-line pb-6 lg:hidden"><FamilyPanel family={family} onChange={setFamily} /></div>
        )}

        {empty ? (
          <div className="mx-auto flex w-full max-w-narrow flex-1 flex-col pb-16 pt-8 sm:pt-20 lg:pt-24">
            <h1 className="font-display text-display text-ink">
            {/* Three lines, broken where the sentence turns. Only a phone narrower than 360px wraps one. */}
            <span className="block">Planning summer</span>
            <span className="block">shouldn&rsquo;t take</span>
            <span className="marker whitespace-nowrap">all winter.</span>
            </h1>
            <p className="mt-5 max-w-measure text-lead text-muted">
              More than 450 summer camps, with dates, hours and prices, in one place. Tell us who you&rsquo;re planning for and we&rsquo;ll lay out the summer week by week, gaps and all.
            </p>
            {/* "More than 450" above and where we have camps below, said before anyone types. Counted
                in the live database on 16 and 19 November 2026: 457 camps in CT, MA, ME, NH, RI and VT. */}
            <p className="mt-4 max-w-measure text-small text-muted">
              <span className="font-semibold text-ink">Now in New England:</span> CT, MA, ME, NH, RI and VT, with more added every day. Most are around Boston and Providence.
            </p>
            <FirstVisit near={near} family={family} />
            <p className="mt-12 font-semibold text-ink">
              Or tell us in your own words
            </p>
            <p className="mt-1 text-small text-muted">
              Type, or tap the microphone and talk. Who&rsquo;s going, their school and grade, the weeks you need.
            </p>
            {/* The example changes every few seconds until the parent clicks into the box. */}
            <div id="start" className="mt-3 scroll-mt-24" onFocus={() => setInBox(true)} onBlur={() => setInBox(false)}>
              <Composer
                size="hero"
                value={input}
                onChange={setInput}
                onSubmit={() => send(input)}
                canSend={!!family}
                busy={busy}
                placeholder={example}
                label="So, who do you need to plan for?"
                voice
              />
              {speechOk && <ReadAloud on={aloud} onToggle={toggleAloud} />}
            </div>
            <div className="mt-5">
              <Starters onPick={send} disabled={!family} />
            </div>
            {familyError && (
              <p className="mt-6 text-small text-error">We couldn&rsquo;t connect. A refresh usually fixes it.</p>
            )}
            {!side && <Landing onAsk={send} disabled={!family} className="mt-16 sm:mt-24" />}
          </div>
        ) : (
          <>
            <div className="mx-auto w-full max-w-narrow flex-1 space-y-10 py-8">
              {messages.map((m, i) => {
                // The newest question stops just under the sticky header. The answer under it is
                // at least a screen tall, so there is always room to scroll the question up there.
                const isLastAsk = i === messages.length - 2 && m.role === 'user'
                const isLastAnswer = i === messages.length - 1 && m.role === 'assistant'
                return (
                  <div key={i} ref={isLastAsk ? lastAskRef : undefined} className={cx(isLastAsk && 'scroll-mt-20', isLastAnswer && 'min-h-page')}>
                    <MessageView message={m} familyId={family?.id} />
                  </div>
                )
              })}
            </div>
            <div className="sticky bottom-0 bg-bg pb-4 pt-2">
              <div className="mx-auto w-full max-w-narrow">
                <Composer
                  value={input}
                  onChange={setInput}
                  onSubmit={() => send(input)}
                  canSend={!!family}
                  busy={busy}
                  placeholder="Reply"
                  voice
                />
                {speechOk && <ReadAloud on={aloud} onToggle={toggleAloud} />}
              </div>
            </div>
          </>
        )}
      </section>

      {/* Family column (desktop), only once there is something in it */}
      {side && family && (
        <aside className="hidden w-72 shrink-0 py-10 lg:block">
          <div className="sticky top-24 space-y-6">
            {!empty && <Button variant="quiet" size="sm" leadingIcon="plus" onClick={newConversation}>New chat</Button>}
            <FamilyPanel family={family} onChange={setFamily} />
          </div>
        </aside>
      )}
    </div>
  )
}

/** Quiet links to the family pages, shown instead of empty panels. */
function QuickLinks({ family, className }: { family: Family; className?: string }) {
  const links: Array<[string, string]> = [['/household', 'Household'], ['/household#calendar', 'Calendar']]
  if (family.can_open_kit) links.push(['/kit', 'Info kit'])
  else if (!family.signed_in) links.push(['/signin', 'Save to an account'])
  return (
    <nav aria-label="Your family" className={cx('text-small text-muted', className)}>
      {links.map(([href, label], i) => (
        <span key={href}>
          {i > 0 && <span aria-hidden="true"> · </span>}
          <a href={href} className="transition-colors hover:text-ink">{label}</a>
        </span>
      ))}
    </nav>
  )
}

function MessageView({ message, familyId }: { message: Message; familyId?: string }) {
  if (message.role === 'user') {
    return (
      <div className="flex justify-end">
        <div className="ml-12 whitespace-pre-wrap rounded-lg bg-accent px-4 py-2.5 text-accent-ink">
          {message.parts.map(p => (p.kind === 'text' ? p.text : '')).join('')}
        </div>
      </div>
    )
  }
  return (
    <div className="space-y-6 text-ink">
      {message.parts.map((p, i) =>
        p.kind === 'text' ? <AgentText key={i} text={p.text} /> : <AgentBlock key={i} data={p.data} familyId={familyId} />,
      )}
      {message.status && (
        <p className="flex items-center gap-2 text-small text-muted">
          <span aria-hidden="true" className="h-1.5 w-1.5 animate-pulse rounded-pill bg-ink" />
          {message.status}…
        </p>
      )}
      {message.error && <p className="text-small text-error">{message.error}</p>}
    </div>
  )
}

function PanelSection({ title, action, children }: { title: string; action?: React.ReactNode; children: React.ReactNode }) {
  return (
    <section className="border-t border-line pt-5 first:border-t-0 first:pt-0">
      <div className="mb-3 flex items-center justify-between gap-2">
        <h2 className="text-small font-semibold text-ink">{title}</h2>
        {action}
      </div>
      {children}
    </section>
  )
}

function FamilyPanel({ family, onChange }: { family: Family; onChange: (f: Family) => void }) {
  const { profile, events } = family
  const feed = family.calendar_url
  const webcal = feed?.replace(/^https?:/, 'webcal:')
  const [copied, setCopied] = useState(false)

  async function resetLink() {
    if (!confirm('Anyone using the current calendar link will lose access. Make a new link?')) return
    onChange(await resetCalendarLink(family.id))
    setCopied(false)
  }

  return (
    <div className="space-y-5">
      {hasProfile(family) && (
        <PanelSection title="Your family">
          <div className="space-y-1 text-small text-ink">
            {profile.home_location && <p>{profile.home_location}</p>}
            {profile.kids?.map((k, i) => (
              <p key={i}>
                {k.name || 'Child'}{kidDetail(k) ? `, ${kidDetail(k)}` : ''}
                {k.interests?.length ? <span className="text-muted"> · {k.interests.join(', ')}</span> : null}
              </p>
            ))}
            {profile.summer_start && profile.summer_end && (
              <p className="text-muted">Summer {profile.summer_start} to {profile.summer_end}</p>
            )}
            {profile.weekly_budget != null && <p className="text-muted">Up to ${profile.weekly_budget} a week</p>}
            {profile.needs?.map((n, i) => <p key={i} className="text-muted">{n}</p>)}
          </div>
        </PanelSection>
      )}

      <ThisWeek familyId={family.id} events={events} />

      {events.length > 0 && (
        <PanelSection title="Family calendar">
          <CalendarList events={events} compact />
          {feed && webcal && (
            <div className="mt-3 flex flex-wrap gap-x-4 gap-y-1 text-caption">
              <a href={`https://calendar.google.com/calendar/r?cid=${encodeURIComponent(webcal)}`} target="_blank" rel="noreferrer" onClick={() => Events.calendarSubscribed('google')} className="font-semibold text-ink hover:underline underline-offset-4">
                Add to Google Calendar
              </a>
              <a href={webcal} onClick={() => Events.calendarSubscribed('webcal')} className="font-semibold text-ink hover:underline underline-offset-4">Apple or Outlook</a>
              <Button variant="quiet" size="sm" onClick={() => { navigator.clipboard?.writeText(feed); setCopied(true); Events.calendarSubscribed('copy') }}>
                {copied ? 'Link copied' : 'Copy private link'}
              </Button>
              <Button variant="quiet" size="sm" onClick={resetLink}>Reset link</Button>
            </div>
          )}
        </PanelSection>
      )}

      <div className="border-t border-line pt-5">
        <QuickLinks family={family} />
      </div>
    </div>
  )
}

/** Everyone's week at a glance. Shown once something with a weekly time is on the calendar. */
function ThisWeek({ familyId, events }: { familyId: string; events: Family['events'] }) {
  const [week, setWeek] = useState<FamilyWeek | null>(null)
  const [offset, setOffset] = useState(0)
  const hasWeekly = events.some(e => e.start_time || e.rrule)

  useEffect(() => {
    if (!hasWeekly) return
    const d = new Date()
    d.setDate(d.getDate() + offset * 7)
    const iso = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
    getFamilyWeek(familyId, iso).then(setWeek).catch(() => setWeek(null))
  }, [familyId, events, offset, hasWeekly])

  if (!hasWeekly || !week) return null
  return (
    <PanelSection
      title={offset === 0 ? 'This week' : `Week of ${new Date(week.week_of + 'T00:00:00').toLocaleDateString(undefined, { month: 'short', day: 'numeric' })}`}
      action={
        <div className="flex items-center gap-1">
          <IconButton icon="chevron-left" label="Previous week" size="sm" onClick={() => setOffset(o => o - 1)} />
          {offset !== 0 && <Button variant="quiet" size="sm" onClick={() => setOffset(0)}>Today</Button>}
          <IconButton icon="chevron-right" label="Next week" size="sm" onClick={() => setOffset(o => o + 1)} />
        </div>
      }
    >
      <WeekView week={week} compact />
    </PanelSection>
  )
}

/** The switch for reading answers aloud, under the chat box. */
function ReadAloud({ on, onToggle }: { on: boolean; onToggle: () => void }) {
  return (
    <button type="button" onClick={onToggle} aria-pressed={on}
      className="mt-2 text-small text-muted underline decoration-line underline-offset-4 hover:text-ink">
      {on ? 'Reading answers aloud. Turn off' : 'Read answers aloud'}
    </button>
  )
}
