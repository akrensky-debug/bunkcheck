'use client'

import { useEffect, useState } from 'react'
import { feeAmount, getCamp, spotsLine, type CampDetail } from '@/lib/api'
import { fieldLabel, listJoin } from '@/lib/format'
import { Events, captureAssistantArrival, track } from '@/lib/analytics'
import TrustBadge from '@/components/TrustBadge'
import RegistrationAlert from '@/components/booking/RegistrationAlert'
import HeartButton from '@/components/HeartButton'
import AskCamp from '@/components/inquiries/AskCamp'
import AskDirectly from '@/components/inquiries/AskDirectly'
import CheckFacts from '@/components/camp/CheckFacts'
import CampPlace from '@/components/camp/CampPlace'
import ShareWeek from '@/components/camp/ShareWeek'
import { campTypeParts } from '@/components/CampCard'
import { CampCalendar, SessionFit, SessionsFitLine, useMySummer } from '@/components/summer/YourWeeks'
import {
  Button, Container, EmptyState, Heading, Icon, Meta, Section, Skeleton, StatusMark, TextLink, cx,
  type StatusTone,
} from '@/components/ui'

const AVAILABILITY: Record<string, { label: string; tone: StatusTone }> = {
  open: { label: 'Open', tone: 'go' },
  waitlist: { label: 'Waitlist', tone: 'caution' },
  full: { label: 'Full', tone: 'stop' },
  unknown: { label: 'Ask the camp', tone: 'neutral' },
}

// States whose public register of licensed youth camps we read (campfinder/ingest/ct_register.py).
const LICENSED: Record<string, { label: string; register: string }> = {
  CT: { label: 'Licensed by the State of Connecticut', register: 'https://data.ct.gov/d/hprw-2usc' },
}

function Fact({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="flex justify-between gap-4 py-2.5">
      <dt className="text-muted">{label}</dt>
      <dd className="text-right text-ink">{children}</dd>
    </div>
  )
}

// What every session has in common, said once above the list instead of on each row.
const ALL_SAME: Record<string, string> = {
  open: 'All are open.',
  waitlist: 'All have a waitlist.',
  full: 'All are full.',
  unknown: 'Ask the camp which have spots.',
}

function shared<T>(values: T[]): T | undefined {
  return values.length > 1 && values.every(v => v != null && v === values[0]) ? values[0] : undefined
}

function sentence(s: string) {
  return s.charAt(0).toUpperCase() + s.slice(1)
}

// If they came here from our search results, go back to them as they were.
function backToResults(e: React.MouseEvent) {
  try {
    const from = document.referrer ? new URL(document.referrer) : null
    if (from && from.origin === location.origin && from.pathname === '/search' && history.length > 1) {
      e.preventDefault()
      history.back()
    }
  } catch {}
}

/** `initial` is the server's copy of the listing (page.tsx), or null when it couldn't get one.
 *  Everything drawn from it must come out the same on the server and in any browser, so dates name
 *  their time zone and numbers their locale. */
export default function CampPage({ id, initial, week = null }: {
  id: string
  initial: CampDetail | null
  /** A week from a shared "Share this week" link (?week=): that session is shown and marked. */
  week?: string | null
}) {
  const [camp, setCamp]         = useState<CampDetail | null>(initial)
  const [problem, setProblem]   = useState<'missing' | 'failed' | null>(null)
  // The family's own summer, when this browser plans one: each session shows how it fits.
  const mySummer = useMySummer()

  useEffect(() => {
    captureAssistantArrival(new URLSearchParams(window.location.search))
  }, [])

  // Arriving from a shared week: bring that session into view, once.
  useEffect(() => {
    if (!week) return
    const row = document.getElementById('shared-week')
    if (row) {
      row.scrollIntoView({ block: 'center' })
      track('week_share', { step: 'arrived' })
    }
  }, [week])

  useEffect(() => {
    getCamp(id)
      .then(data => { setCamp(data); setProblem(null); Events.campDetailViewed(data.id) })
      // Taken down since the server's copy: say so. Any other trouble: keep what we have.
      .catch(e => setProblem(e?.status === 404 ? 'missing' : 'failed'))
  }, [id])

  if (!camp && !problem) return (
    <Container className="space-y-4 py-16">
      <Skeleton className="h-10 w-2/3" />
      <Skeleton rows={3} />
    </Container>
  )

  if (!camp || problem === 'missing') return (
    <Container><EmptyState title={problem === 'missing' ? 'Camp not found.' : 'We couldn\u2019t load this camp. Try again in a minute.'} action={<Button href="/search" variant="secondary">Browse camps</Button>} /></Container>
  )

  // null means the listing doesn't say: it goes in the one "Not listed yet" line, never as "No".
  const facts = [
    { label: 'Transport', field: 'transportation', value: camp.transportation, yes: 'Yes' },
    { label: 'Extended care', field: 'extended_care', value: camp.extended_care, yes: 'Yes' },
    { label: 'Meals', field: 'meals_included', value: camp.meals_included, yes: 'Included' },
    { label: 'Financial aid', field: 'financial_aid', value: camp.financial_aid, yes: 'Available' },
  ]
  const missing = [...new Set([
    ...facts.filter(f => f.value == null).map(f => f.field),
    ...(camp.trust_summary?.fields_missing ?? []).filter(f => f !== 'price_min'),   // weekly price covers it
  ])].map(fieldLabel)
  const anyFact = facts.some(f => f.value != null) || !!camp.indoor_outdoor || !!camp.gender_policy
    || !!(!camp.price_per_week && camp.price_on_request)

  const sessions = camp.sessions ?? []
  // Last season's details are a placeholder until the camp posts the summer parents are planning.
  // A camp with day and overnight places: say both prices, so a day family doesn't read the overnight one as theirs.
  const weekly = Math.round(camp.price_per_week ?? 0)
  const both = `$${weekly.toLocaleString('en-US')}/week` !== camp.day_price_label && camp.day_price_label
  const price = both
    ? `${both.replace('/week', ' a week')} by day, $${weekly.toLocaleString('en-US')} a week overnight`
    : `$${weekly} a week`
  const oldPrice = !!(camp.last_season && camp.season_year && camp.price_per_week)
  const ages = camp.ages_label ?? (camp.age_min != null && camp.age_max != null ? `Ages ${camp.age_min} to ${camp.age_max}` : null)
  const now = new Date()
  const planYear = now.getMonth() < 6 ? now.getFullYear() : now.getFullYear() + 1
  const sharedPrice = shared(sessions.map(s => (s.price ? Math.round(s.price) : null)))
  const sharedAvail = shared(sessions.map(s => (AVAILABILITY[s.availability] ? s.availability : 'unknown')))
  const sessionsLine = [
    sharedPrice != null && `Every session is $${sharedPrice.toLocaleString('en-US')}.`,
  ].filter(Boolean).join(' ')

  return (
    <Container className="py-10 sm:py-14">
      {/* Search isn't open on the hand-raiser host (lib/site-mode.ts), where this link bounced to the home page. */}
      {/* Back to the results they came from (with their town and filters), not an empty search. */}
      <TextLink href="/search" tone="muted" className="hit mb-10 text-small" data-app-only onClick={backToResults}>
        <Icon name="arrow-left" size={14} />Back to results
      </TextLink>

      {/* Header */}
      <header className="mb-12 flex flex-col gap-8 md:flex-row md:items-end md:justify-between">
        <div className="min-w-0">
          <Meta className="mb-3" parts={[...campTypeParts(camp), `${camp.city}, ${camp.state}`]} />
          <div className="mb-2 flex items-start justify-between gap-4">
            <Heading level="h1">{camp.name}</Heading>
            <HeartButton campId={camp.id} campName={camp.name} size="lg" className="mt-1" />
          </div>
          {/* What a parent asks first, under the name on every screen. On a phone the quick facts
              come last, so ages, price and extended care can't wait there. */}
          {/* Last season's price is a placeholder: it stays out of this bold line and sits under it, muted. */}
          <p className={cx('text-body font-semibold text-ink', oldPrice ? 'mb-1' : 'mb-4')}>{[
            ages,
            camp.price_per_week && !oldPrice ? price : null,
            camp.extended_care === true ? 'Extended care' : null,
          ].filter(Boolean).join(' \u00b7 ')}</p>
          {oldPrice && (
            <p className="mb-4 text-small text-muted">
              {camp.season_year} price, for reference: {price}. {planYear} not posted yet.
            </p>
          )}
          <CampPlace camp={camp} />
          <TrustBadge status={camp.verification_status} aca={camp.aca_accredited} />
          {/* From the state's own register. Nothing shows when we haven't matched one: some camps are exempt. */}
          {camp.license && LICENSED[camp.license.state] && (
            <p className="mt-2 flex items-center gap-1.5 text-small font-semibold text-checked">{/* ui-check-ignore: trust, drawn like TrustMark */}
              <Icon name="check" size={14} />{LICENSED[camp.license.state].label}
            </p>
          )}
          {camp.trust_summary?.confirmed_by_camp_at && (
            <p className="mt-2 flex items-center gap-1.5 text-small font-semibold text-checked">{/* ui-check-ignore: trust, drawn like TrustMark */}
              <Icon name="check" size={14} />
              Confirmed by the camp on {new Date(camp.trust_summary.confirmed_by_camp_at).toLocaleDateString('en-US', { month: 'long', day: 'numeric', year: 'numeric', timeZone: 'America/New_York' })}
            </p>
          )}
          {camp.last_updated_date && (
            <p className="mt-2 text-caption text-muted">
              Last updated {/* a day, stored at midnight UTC */}{new Date(camp.last_updated_date).toLocaleDateString('en-US', { month: 'short', year: 'numeric', timeZone: 'UTC' })}
            </p>
          )}
        </div>

        {/* Primary actions */}
        <div className="flex shrink-0 flex-col gap-3 sm:flex-row sm:items-center md:flex-col md:items-stretch">
          {camp.website_url && (
            <Button
              href={camp.website_url}
              external
              icon="external"
              size="lg"
              onClick={() => Events.outboundSiteClicked(camp.id, camp.website_url!)}
            >
              Visit camp website
            </Button>
          )}
          <Button href={`/register/${camp.id}`} variant="secondary" size="lg">Get ready to register</Button>
          {camp.registration_url && (
            <Button href={camp.registration_url} external variant="link" className="self-center">Register directly</Button>
          )}
        </div>
      </header>

      <div className="grid gap-12 md:grid-cols-3 md:gap-16">
        {/* Main content */}
        <div className="space-y-12 md:col-span-2">
          {(camp.description_full || camp.description_short) && (
            <Section title="About this camp">
              <p className="max-w-measure text-body text-ink">{camp.description_full || camp.description_short}</p>
            </Section>
          )}

          {camp.sessions && camp.sessions.length > 0 && (
            <Section title={camp.last_season ? 'Last summer\u2019s weeks' : camp.season_year ? `${camp.season_year} sessions` : 'Sessions'}>
              {/* Last summer's weeks are over: no spots to ask about, and their price is under the name. */}
              {!camp.last_season && (sessionsLine || sharedAvail) && (
                <p className="mb-3 flex flex-wrap items-baseline gap-x-2 text-body text-ink">
                  {sessionsLine && <span>{sessionsLine}</span>}
                  {sharedAvail && (
                    <StatusMark tone={AVAILABILITY[sharedAvail].tone} size="md" weight="regular">{ALL_SAME[sharedAvail]}</StatusMark>
                  )}
                </p>
              )}
              {mySummer && <SessionsFitLine board={mySummer} sessions={camp.sessions} />}
              {mySummer && <CampCalendar board={mySummer} sessions={camp.sessions} />}
              <OldWeeks show={!!camp.last_season} count={sessions.length} year={camp.season_year} planYear={planYear}>
              <ul className="divide-y divide-line border-y border-line">
                {camp.sessions.map(s => {
                  const avail = AVAILABILITY[s.availability] ?? AVAILABILITY.unknown
                  // The week a shared link points at: its session is marked and scrolled to.
                  const shared = !!week && s.start_date <= week && week <= s.end_date
                  return (
                    <li key={s.id} id={shared ? 'shared-week' : undefined}
                      className={cx('flex scroll-mt-24 items-start justify-between gap-4 py-4', shared && '-mx-2 rounded-sm bg-tint px-2')}>
                      <div className="min-w-0">
                        <p className={cx('text-body font-semibold', camp.last_season ? 'text-muted' : 'text-ink')}>{s.name || 'Session'}</p>
                        <p className="text-small text-muted">
                          {new Date(s.start_date + 'T00:00:00').toLocaleDateString('en-US', { month: 'short', day: 'numeric' })}
                          {' to '}
                          {new Date(s.end_date + 'T00:00:00').toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })}
                        </p>
                        {!camp.last_season && spotsLine(s) && (
                          <p className="text-caption text-muted">{spotsLine(s)}</p>
                        )}
                        {mySummer && <SessionFit board={mySummer} session={s} />}
                        {/* Only this summer's weeks: nobody plans around last year's. */}
                        {!camp.last_season && (
                          <ShareWeek campName={camp.name} campPath={`/camps/${camp.slug || camp.id}`} day={s.start_date} />
                        )}
                      </div>
                      {(sharedPrice == null || (sharedAvail == null && !camp.last_season)) && (
                        <div className="shrink-0 text-right">
                          {s.price && sharedPrice == null && <p className="text-body font-semibold text-ink">${Math.round(s.price).toLocaleString('en-US')}</p>}
                          {sharedAvail == null && !camp.last_season && <StatusMark tone={avail.tone} size="md">{avail.label}</StatusMark>}
                        </div>
                      )}
                    </li>
                  )
                })}
              </ul>
              </OldWeeks>
            </Section>
          )}

          {camp.activities && camp.activities.length > 0 && (
            <Section title="Activities">
              <p className="max-w-measure text-body text-ink">{camp.activities.map((a, i) => (i ? a : sentence(a))).join(', ')}</p>
            </Section>
          )}

          {/* id: the registration calendar links "Tell me when it's posted" here. */}
          <div id="registration" className="scroll-mt-24"><RegistrationAlert campId={camp.id} /></div>
          {camp.takes_questions
            ? <AskCamp campId={camp.id} campName={camp.name} />
            : <AskDirectly camp={camp} />}
        </div>

        {/* Side column */}
        <aside className="space-y-10 text-small">
          {(anyFact || missing.length > 0) && (
          <section>
            <h2 className="mb-2 text-small font-semibold text-ink">Quick facts</h2>
            {anyFact && (
            <dl className="divide-y divide-line border-y border-line">
              {!camp.price_per_week && camp.price_on_request && (
                <Fact label="Price">Rates on request. The camp gives them when you ask.</Fact>
              )}
              {camp.indoor_outdoor && <Fact label="Setting">{sentence(camp.indoor_outdoor)}</Fact>}
              {camp.gender_policy && <Fact label="Gender">{sentence(camp.gender_policy)}</Fact>}
              {facts.map(f => f.value != null && <Fact key={f.label} label={f.label}>{f.value ? f.yes : 'No'}</Fact>)}
            </dl>
            )}
            {missing.length > 0 && (
              <p className={cx('text-muted', anyFact && 'mt-3')}>
                Not listed yet: {listJoin(missing)}. <a href="#ask-camp" className="font-semibold text-ink underline underline-offset-4">Ask the camp</a>
              </p>
            )}
          </section>
          )}

          {/* Parents confirm or report a fact (docs/parent-checks.md). Nothing shows here until a person has looked. */}
          <CheckFacts campId={camp.id} campName={camp.name} />

          {camp.fees && camp.fees.length > 0 && (
            <section>
              <h2 className="mb-2 text-small font-semibold text-ink">Costs beyond tuition</h2>
              <dl className="divide-y divide-line border-y border-line">
                {camp.fees.map(fee => (
                  <Fact key={`${fee.name}-${fee.per}`} label={fee.required ? fee.name : `${fee.name} (optional)`}>
                    {feeAmount(fee)}
                    {fee.note && <span className="block text-muted">{fee.note}</span>}
                  </Fact>
                ))}
              </dl>
            </section>
          )}

          {(camp.email || camp.phone) && (
            <section>
              <h2 className="mb-2 text-small font-semibold text-ink">Contact</h2>
              <div className="space-y-1 text-ink">
                {camp.email && <p className="break-all"><a href={`mailto:${camp.email}`} className="hover:underline underline-offset-4">{camp.email}</a></p>}
                {camp.phone && <p>{camp.phone}</p>}
              </div>
            </section>
          )}

          {camp.trust_summary && (camp.verification_status === 'unverified' || camp.trust_summary.fields_verified.length > 0
            || (camp.license && LICENSED[camp.license.state])) && (
            <section>
              {(camp.trust_summary.fields_verified.length > 0 || (camp.license && LICENSED[camp.license.state])) && (
              <>
              <h2 className="mb-2 text-small font-semibold text-ink">About this listing</h2>
              <div className="mb-3 space-y-1 text-muted">
                {camp.trust_summary.fields_verified.length > 0 && (
                  <p>{camp.trust_summary.fields_verified.length} details verified</p>
                )}
                {camp.license && LICENSED[camp.license.state] && (
                  <p>
                    Youth camp license {camp.license.number}, current through {new Date(camp.license.expires + 'T00:00:00Z').toLocaleDateString('en-US', { month: 'long', day: 'numeric', year: 'numeric', timeZone: 'UTC' })}.{' '}
                    <a href={LICENSED[camp.license.state].register} target="_blank" rel="noreferrer" className="underline underline-offset-4 hover:text-ink">See the state&rsquo;s list</a>
                  </p>
                )}
              </div>
              </>
              )}
              {camp.verification_status === 'unverified' && (
                <TextLink
                  href={`/operators/claim?camp_id=${camp.id}`}
                  arrow
                  onClick={() => Events.claimFlowStarted(camp.id)}
                >
                  Own this camp? Claim your listing
                </TextLink>
              )}
            </section>
          )}
        </aside>
      </div>
    </Container>
  )
}

/** Last summer's weeks, folded away: there for reference, never ahead of this summer's facts. */
function OldWeeks({ show, count, year, planYear, children }: {
  show: boolean
  count: number
  year?: number | null
  planYear: number
  children: React.ReactNode
}) {
  if (!show) return <>{children}</>
  return (
    <details>
      <summary className="cursor-pointer text-small font-semibold text-ink">
        {count === 1 ? 'See the week' : `See all ${count} weeks`}{year ? ` from ${year}` : ''}
      </summary>
      <p className="mt-3 text-small text-muted">These may change for {planYear}.</p>
      <div className="mt-3">{children}</div>
    </details>
  )
}
