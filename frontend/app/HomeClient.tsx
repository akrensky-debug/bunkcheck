'use client'

import { useEffect, useRef, useState } from 'react'
import { useRouter } from 'next/navigation'
import { Events, captureAssistantArrival, track } from '@/lib/analytics'
import {
  ChatRefused, existingFamily, kidDetail, loadFamily, resetCalendarLink, streamChat,
  type AgentEvent, type Family, type UIData,
} from '@/lib/agent'
import { AgentBlock, AgentText, CalendarList } from '@/components/agent/AgentBlocks'
import { WeekView } from '@/components/agent/ActivityBlocks'
import { getFamilyWeek, type FamilyWeek } from '@/lib/activities'
import { Landing } from '@/components/home/Landing'
import FirstPlan from '@/components/home/FirstPlan'
import { carryPlan } from '@/lib/device-plan'
import type { FirstLook } from '@/lib/first-look'
import { Button, Composer, IconButton, cx } from '@/components/ui'
import { AddToCalendar } from '@/components/AddToCalendar'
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

export default function AgentHome({ near = null, example = null }: {
  near?: { lat: number; lng: number } | null
  example?: FirstLook | null
}) {
  const [family, setFamily] = useState<Family | null>(null)
  // False until we know whether this browser has a family. A new visitor doesn't, and gets none here.
  const [ready, setReady] = useState(false)
  const [familyError, setFamilyError] = useState(false)
  const [messages, setMessages] = useState<Message[]>([])
  const [conversationId, setConversationId] = useState<string | null>(null)
  const [input, setInput] = useState('')
  const [busy, setBusy] = useState(false)
  const [panelOpen, setPanelOpen] = useState(false)
  // The assistant waits behind one button until there's a plan to ask about, or the parent came to ask.
  const [hasPlan, setHasPlan] = useState(false)
  const [asking, setAsking] = useState(false)
  const [cameToAsk, setCameToAsk] = useState(false)
  const lastAskRef = useRef<HTMLDivElement>(null)
  const [aloud, setAloud] = useState(false)
  // Offered to someone who talks to it, or who already turned it on.
  const [offerAloud, setOfferAloud] = useState(false)
  const wasBusy = useRef(false)

  useEffect(() => { setAloud(readAloudOn()); setOfferAloud(readAloudOn()) }, [])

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
    existingFamily()
      .then(f => {
        // Caregivers and viewers see their jobs and the calendar, not the planning chat.
        if (f?.role === 'caregiver' || f?.role === 'viewer') router.replace('/household')
        else setFamily(f)
      })
      .catch(() => setFamilyError(true))
      .finally(() => setReady(true))
    // Arriving from ChatGPT or another assistant: pre-fill what the parent was asking for.
    const params = new URLSearchParams(window.location.search)
    const q = params.get('q')
    if (q) setInput(q.slice(0, 1000))
    // /#ask is how the other pages send someone to the assistant.
    const toAsk = () => { setAsking(true); setCameToAsk(true) }
    const hash = () => { if (window.location.hash === '#ask') { toAsk(); window.scrollTo({ top: 0 }) } }
    if (q) toAsk()
    hash()
    window.addEventListener('hashchange', hash)
    captureAssistantArrival(params, !!q)
    return () => window.removeEventListener('hashchange', hash)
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
    if (!message || busy || !ready) return
    setInput('')
    setBusy(true)
    setMessages(prev => [
      ...prev,
      { role: 'user', parts: [{ kind: 'text', text: message }] },
      { role: 'assistant', parts: [], status: 'Thinking' },
    ])
    track('agent_message_sent', { conversation_id: conversationId, first: !conversationId })
    try {
      // The first question starts her family: the assistant plans from it.
      const mine = await carryPlan(family ?? await loadFamily())
      setFamily(mine)
      await streamChat({ family_id: mine.id, conversation_id: conversationId, message }, handleEvent)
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

  const readAloud = offerAloud && canSpeak() && <ReadAloud on={aloud} onToggle={toggleAloud} />

  const ask = (
    <div id="ask" className="scroll-mt-24">
      <Composer
        size="hero"
        value={input}
        onChange={setInput}
        onSubmit={() => send(input)}
        canSend={ready}
        busy={busy}
        placeholder="Ask about any camp"
        label="Ask a question about camps"
        autoFocus={asking}
        voice
        onTalk={() => setOfferAloud(true)}
      />
      {readAloud}
    </div>
  )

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
            {/* Andrew's line, 30 December 2026. The marker sits on the promise the page then keeps:
                the weeks laid out below. */}
            <h1 className="font-display text-display text-ink">
              <span className="block">We&rsquo;ll figure out</span>
              {/* Broken after "camp" at every width: the text column is narrow enough on a laptop
                  too that "you." would otherwise sit alone. */}
              <span className="block">summer camp</span>
              <span className="block">for you.</span>
              <span className="marker whitespace-nowrap">Week by week.</span>
            </h1>
            {/* Andrew's subhead, 30 December 2026; split in two and trimmed, 31 December. */}
            <div className="mb-8 mt-5 max-w-measure space-y-3 text-lead text-muted">
              <p>Parents finally have some help. We&rsquo;ll make it easier to plan, schedule and book your family&rsquo;s summer.</p>
              <p>Enter your town to see real camps near you, with dates and prices.</p>
            </div>
            {cameToAsk && <div className="mb-8">{ask}</div>}
            <FirstPlan near={near} family={family} ready={ready} example={example} onPlan={() => setHasPlan(true)} />
            {hasPlan && !cameToAsk && (
              <div className="mt-8">
                {asking ? ask : (
                  <Button variant="secondary" size="lg" leadingIcon="chat" onClick={() => setAsking(true)}>Ask a question</Button>
                )}
              </div>
            )}
            {familyError && (
              <p className="mt-6 text-small text-error">We couldn&rsquo;t connect. A refresh usually fixes it.</p>
            )}
            {!side && <Landing className="mt-16 sm:mt-24" />}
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
                  canSend={ready}
                  busy={busy}
                  placeholder="Reply"
                  voice
                  onTalk={() => setOfferAloud(true)}
                />
                {readAloud}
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

  async function resetLink() {
    if (!confirm('Anyone using the current calendar link will lose access. Make a new link?')) return
    onChange(await resetCalendarLink(family.id))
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
          {feed && (
            <div className="mt-3 space-y-1">
              <AddToCalendar feed={feed} name="Family camp plan (Bunkcheck)" privateLink compact track />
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
