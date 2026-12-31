'use client'

import { useEffect, useMemo, useRef, useState } from 'react'
import { useRouter } from 'next/navigation'
import { loadFamily, type Family } from '@/lib/agent'
import { carryPlan } from '@/lib/device-plan'
import {
  addPick, confirmAnswer, answerBrief, getBoard, getBrief, removePick, skipQuestion, updatePick,
  type AwayRange, type Board, type Brief, type BriefField, type BriefUpdate, type Context, type Option, type Pick, type Week,
} from '@/lib/summer'
import { AnswerChips, QuestionCard, settled } from '@/components/summer/Questions'
import { KidLines, SummerBoard } from '@/components/summer/Board'
import { ShareWithFriends } from '@/components/summer/ShareWithFriends'
import { Trips } from '@/components/summer/Trips'
import { AddToCalendar } from '@/components/AddToCalendar'
import { Button, Container, Heading, Notice, Text, TextLink, cx } from '@/components/ui'

const API = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

/** Camps and prices are on screen once the board offers options: budget and drive questions matter then. */
function contextFor(board: Board | null): Context[] {
  return board?.kids.some(k => k.cells.some(c => c.options.length || c.picks.length)) ? ['suggestions', 'prices'] : []
}

function summerYear() {
  const now = new Date()
  return now.getMonth() < 6 ? now.getFullYear() : now.getFullYear() + 1
}

export default function SummerPage() {
  const router = useRouter()
  const [family, setFamily] = useState<Family | null>(null)
  const [brief, setBrief] = useState<Brief | null>(null)
  const [board, setBoard] = useState<Board | null>(null)
  const [schools, setSchools] = useState<string[]>([])
  const [editing, setEditing] = useState<BriefField | null>(null)
  const [history, setHistory] = useState<BriefField[]>([])
  const [showLater, setShowLater] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  // Each save gets a number. The board shown is fresh when it was loaded after the latest save.
  const latest = useRef(0)
  const [saved, setSaved] = useState(0)
  const [boardAt, setBoardAt] = useState(0)
  const boardSeen = useRef(false)
  // Trips save as one list, so the newest list is kept here: two quick taps must not drop one.
  const [trips, setTrips] = useState<AwayRange[]>([])
  const [editingTrip, setEditingTrip] = useState<number | 'new' | null>(null)
  useEffect(() => { setTrips(family?.profile.away ?? []) }, [family])

  const context = useMemo(() => contextFor(board), [board])

  useEffect(() => {
    loadFamily()
      .then(carryPlan)
      .then(async f => {
        if (f.role === 'caregiver' || f.role === 'viewer') return router.replace('/household')
        setFamily(f)
        // The questions depend on what the board shows (budget once prices are on screen), so the
        // board comes first: otherwise a reload drops the question the parent was just asked.
        const bd = await getBoard(f.id)
        const b = await getBrief(f.id, contextFor(bd))
        setBoard(bd)
        setBrief(b)
      })
      .catch(e => setError(e.message || 'Could not load your summer'))
    fetch(`${API}/api/v1/schools`).then(r => (r.ok ? r.json() : [])).then(setSchools).catch(() => {})
  }, [])

  /**
   * Save, then let the parent carry on: the card is busy only while the save itself runs. The
   * board and the family catch up behind it; a newer save makes an older refresh stand down.
   */
  async function run(step: (familyId: string) => Promise<Brief | Board | void>) {
    if (!family) return
    setBusy(true)
    setError('')
    let out: Brief | Board | void
    try {
      out = await step(family.id)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Something went wrong')
      setBusy(false)
      return
    }
    const mine = ++latest.current
    setSaved(mine)
    // A step returns the questions (they have chips) or the board (it has kids). Both carry weeks.
    const isBrief = !!out && 'chips' in out
    const isBoard = !!out && 'kids' in out
    if (isBrief) setBrief(out as Brief)
    if (isBoard) { setBoard(out as Board); setBoardAt(mine) }
    setBusy(false)
    void catchUp(family.id, mine, isBrief, isBoard ? out as Board : null)
  }

  async function catchUp(familyId: string, mine: number, haveBrief: boolean, haveBoard: Board | null) {
    try {
      const [f, bd] = await Promise.all([loadFamily(), haveBoard ?? getBoard(familyId)])
      if (mine !== latest.current) return  // a newer save is catching up instead
      setFamily(f)
      setBoard(bd)
      setBoardAt(mine)
      if (!haveBrief) {
        const b = await getBrief(familyId, contextFor(bd))
        if (mine === latest.current) setBrief(b)
      }
    } catch (e) {
      if (mine === latest.current) setError(e instanceof Error ? e.message : 'Something went wrong')
    }
  }

  const current = editing ?? brief?.next_question?.field ?? null
  const question = current && brief
    ? (brief.next_question?.field === current ? brief.next_question : { field: current, prompt: PROMPTS[current], returning: false })
    : null

  const answer = (u: BriefUpdate) => {
    const field = current
    run(id => answerBrief(id, u, context)).then(() => {
      if (field) setHistory(h => [...h.filter(x => x !== field), field])
      setEditing(null)
    })
  }
  const skip = (notSure: boolean) => {
    const field = current
    if (!field) return
    run(id => skipQuestion(id, field, notSure, context)).then(() => {
      setHistory(h => [...h.filter(x => x !== field), field])
      setEditing(null)
    })
  }
  const confirm = () => {
    const field = current
    if (!field) return
    run(id => confirmAnswer(id, field, context)).then(() => setEditing(null))
  }
  const back = () => {
    const prev = history.findLast(f => f !== current)
    if (prev) setEditing(prev)
  }

  const onAdd = (kid: string, week: string, o: Option, choose: boolean) =>
    run(id => addPick(id, { child_name: kid, week_of: week, camp_id: o.camp_id, session_id: o.session_id, state: choose ? 'chosen' : 'idea' }))
  const onChoose = (p: Pick) => run(id => updatePick(id, p.id, { state: 'chosen' }))
  const onRemove = (p: Pick) => run(id => removePick(id, p.id))
  const saveTrips = (next: AwayRange[]) => run(async id => {
    const b = await answerBrief(id, { away: next }, context)
    setTrips(next)
    setEditingTrip(null)
    return b
  })
  const onAway = (w: Week) =>
    saveTrips([...trips, { label: 'Away', start_date: w.first_day, end_date: w.last_day, child_name: null }]
      .sort((a, b) => a.start_date.localeCompare(b.start_date)))
  const onEditTrip = (kid: string, w: Week) => {
    const i = trips.findIndex(t => t.start_date <= w.last_day && t.end_date >= w.first_day
      && (!t.child_name || t.child_name.toLowerCase() === kid.toLowerCase()))
    setEditingTrip(i < 0 ? 'new' : i)
    document.getElementById('trips')?.scrollIntoView({ block: 'start' })
  }

  if (!family || !brief || !board) {
    return <Container size="narrow" className="py-16"><Text tone="muted">{error || 'Loading your summer…'}</Text></Container>
  }

  const isNew = !brief.chips.length
  // The questions carry the summer's weeks, so the weeks question has them the moment it's asked.
  const weeks = brief.weeks?.length ? brief.weeks : board.weeks
  // Until the parent says which weeks need camp, a board would mark every week red on a guess.
  // Once it has been on screen it stays while it catches up, marked as updating. Before that it
  // waits for a board loaded after the latest save, so it never appears out of date.
  const fresh = boardAt === saved
  const showBoard = board.ready && brief.next_question?.field !== 'camp_weeks' && (fresh || boardSeen.current)
  if (showBoard && fresh) boardSeen.current = true

  // The parent's own feed once signed in, with their jobs; a guest's plan has one link.
  const feed = family.my_calendar_url ?? family.calendar_url

  return (
    <Container size="wide" className="space-y-10 py-12 sm:py-16">
      <header className="max-w-narrow space-y-3">
        <Heading level="h1">Plan your summer</Heading>
        <Text tone="muted">
          {isNew
            ? 'Answer what you can and skip the rest. You can change anything later.'
            : 'Tap an answer to change it. Everything saves as you go.'}
        </Text>
        <AnswerChips chips={brief.chips} onEdit={f => setEditing(f)} />
      </header>

      {error && <Notice tone="error" className="max-w-narrow">{error}</Notice>}

      <div className="max-w-narrow">
        {/* The questions that shape the summer stay open, one after another. Only the later
            ones (budget, drive, booked elsewhere) wait on one line above the board. */}
        {question && showBoard && !editing && !SHAPES_THE_SUMMER.includes(question.field) ? (
          <div className="flex flex-wrap items-center gap-x-4 gap-y-2 border-y border-line py-4">
            <Text>
              <span className="text-muted">Next question: </span>
              <span className="font-semibold">{question.prompt}</span>
            </Text>
            <Button variant="secondary" size="sm" onClick={() => setEditing(question.field)}>Answer</Button>
          </div>
        ) : question ? (
          <QuestionCard
            question={question}
            profile={family.profile as Family['profile'] & Record<string, unknown>}
            weeks={weeks}
            schools={schools}
            busy={busy}
            canGoBack={history.some(f => f !== current)}
            onAnswer={answer}
            onSkip={skip}
            onBack={back}
            onDone={editing ? () => setEditing(null) : undefined}
            unsettled={brief.chips.find(c => c.field === current && !settled(c))}
            onConfirm={confirm}
          />
        ) : (
          <div className="flex flex-wrap items-center gap-x-6 gap-y-2 border-y border-line py-4">
            <Text tone="muted">That&rsquo;s everything for now.</Text>
            <TextLink href="/#ask" arrow className="text-small">Ask the assistant</TextLink>
          </div>
        )}
        {brief.finish_later.length > 0 && (
          <div className="pt-4">
            <Button variant="quiet" onClick={() => setShowLater(s => !s)} aria-expanded={showLater}>
              Finish later ({brief.finish_later.length})
            </Button>
            {showLater && (
              <ul className="mt-2 space-y-1">
                {brief.finish_later.map(i => (
                  <li key={i.field}>
                    <Button variant="link" size="sm" onClick={() => setEditing(i.field)}>{i.prompt}</Button>
                  </li>
                ))}
              </ul>
            )}
          </div>
        )}
      </div>

      {/* Here from the first visit, before any question is answered: a vacation is often the first thing a parent knows. */}
      <Trips trips={trips} board={board} busy={busy} editing={editingTrip} onEdit={setEditingTrip} onSave={saveTrips} />

      {showBoard ? (
        <div aria-busy={!fresh} className={cx('transition-opacity duration-150', !fresh && 'opacity-60')}>
          <SummerBoard board={board} busy={busy || !fresh} home={family.profile.home_location ?? null}
            overnight={family.profile.sleepaway === true} onAdd={onAdd} onChoose={onChoose} onRemove={onRemove}
            onAway={onAway} onEditTrip={onEditTrip} />
        </div>
      ) : (
        <div className="max-w-narrow">
          <KidLines kids={board.kids} year={summerYear()} />
          {/* Every question skipped: say what the weeks are waiting for, and open it. */}
          {!question && !board.kids.length && (
            <div className="space-y-3">
              <Text>Add a first name and we&rsquo;ll lay out the summer week by week.</Text>
              <Button onClick={() => setEditing('kids')}>Add your kids</Button>
            </div>
          )}
        </div>
      )}

      {feed && (showBoard || trips.length > 0) && (
        <section className="max-w-narrow space-y-4 border-t border-line pt-6" aria-labelledby="in-calendar">
          <div className="space-y-2">
            <Heading level="h3" id="in-calendar">Connect your calendar</Heading>
            <Text tone="muted">
              Send your trips and camps to Google, Apple or Outlook. Camps you haven&rsquo;t booked are marked &ldquo;not booked.&rdquo;
            </Text>
          </div>
          <AddToCalendar feed={feed} name="Family plans (Bunkcheck)" privateLink track />
        </section>
      )}

      {family.signed_in && showBoard && <ShareWithFriends familyId={family.id} />}

      {!family.signed_in && brief.chips.length > 0 && (
        <div className="max-w-narrow border-t border-line pt-6">
          <Text>Save your summer so you can come back to it, and share it with your partner.</Text>
          <Button href="/signin" variant="secondary" className="mt-3">Save your summer</Button>
        </div>
      )}
    </Container>
  )
}

/** Asked one after another as the full question, even once the board is up (summer_brief.CORE). */
const SHAPES_THE_SUMMER: BriefField[] = ['kids', 'home', 'school', 'camp_weeks', 'sleepaway', 'care_hours', 'interests']

const PROMPTS: Record<BriefField, string> = {
  kids: 'Who’s going to camp?',
  home: 'What town are you in?',
  school: 'Which school do they go to?',
  camp_weeks: 'Which weeks do you need camp?',
  sleepaway: 'Are you open to overnight camp?',
  care_hours: 'Roughly when do you need care?',
  interests: 'What are they into?',
  weekly_budget: 'About how much a week, per kid?',
  max_drive_minutes: 'How far will you drive?',
  booked_elsewhere: 'Anything already booked outside Bunkcheck?',
}
