'use client'

import { useEffect, useRef, useState, Suspense } from 'react'
import { useSearchParams, useRouter } from 'next/navigation'
import { nearestPlace, placeSuggestions, searchCamps, type CampSearchResult } from '@/lib/api'
import { Events } from '@/lib/analytics'
import { rememberTown } from '@/lib/town'
import CampCard from '@/components/CampCard'
import { Button, ChoiceChip, Container, EmptyState, List, SearchBar, SearchField, Skeleton, Text, TextLink } from '@/components/ui'


const PAGE = 20
const MAX = 50  // the most one search returns (models/search.py)

function SearchResults() {
  const params = useSearchParams()
  const router = useRouter()

  const location   = params.get('location') || ''
  const age        = params.get('age') ? Number(params.get('age')) : undefined
  const camp_type  = params.get('camp_type') || undefined
  const category   = params.get('category') || undefined
  const nearest    = params.get('sort') === 'distance'

  const [results, setResults]     = useState<CampSearchResult[]>([])
  // The town as the API understood it ("South Kingstown, RI"), and whether it knew it at all.
  const [place, setPlace]         = useState(location)
  const [placeFound, setPlaceFound] = useState(true)
  const [towns, setTowns]         = useState<string[]>([])
  const [loading, setLoading]     = useState(!!location)
  const [error, setError]         = useState('')
  const [locating, setLocating]   = useState(false)
  const [locError, setLocError]   = useState('')
  // 20 first; "Show more" asks for the most the API gives (50).
  const [limit, setLimit]         = useState(PAGE)

  // Search form state (for inline re-search)
  const [loc, setLoc]       = useState(location)
  const [ageVal, setAgeVal] = useState(age?.toString() ?? '')
  // What's in the Where box right now, so a slow lookup never replaces a town typed meanwhile.
  const typed = useRef(location)
  useEffect(() => { typed.current = loc }, [loc])

  useEffect(() => {
    if (!location) { setLoading(false); return }
    setLoading(true)
    setError('')
    Events.searchSubmitted({ location, age, camp_type, category })

    searchCamps({
      location,
      age,
      camp_type,
      categories: category ? [category] : undefined,
      limit,
      sort: nearest ? 'distance' : 'best_match',
    })
      .then(data => {
        setResults(data.results)
        setPlace(data.location)
        setPlaceFound(data.location_found !== false)
        if (data.location_found !== false) { setLoc(data.location); rememberTown(data.location) }
        Events.resultsViewed({ count: data.total, location })
      })
      .catch(() => setError('Search failed. Please try again.'))
      .finally(() => setLoading(false))
  }, [location, age, camp_type, category, nearest, limit])

  // Known towns for the Where box, a beat after typing stops.
  useEffect(() => {
    if (loc === place) return
    const t = setTimeout(() => { placeSuggestions(loc).then(setTowns) }, 150)
    return () => clearTimeout(t)
  }, [loc, place])

  // A new search starts back at the first 20.
  useEffect(() => { setLimit(PAGE); setResults([]) }, [location, age, camp_type, category, nearest])

  function setSort(byDistance: boolean) {
    const p = new URLSearchParams(params.toString())
    if (byDistance) p.set('sort', 'distance'); else p.delete('sort')
    router.replace(`/search?${p.toString()}`, { scroll: false })
  }

  function go(where: string) {
    const p = new URLSearchParams({ location: where })
    if (ageVal) p.set('age', ageVal)
    if (nearest) p.set('sort', 'distance')
    router.push(`/search?${p.toString()}`)
  }

  function handleReSearch(e: React.FormEvent) {
    e.preventDefault()
    go(loc)
  }

  // Near me: the browser asks permission, we turn the position into the nearest town we know and
  // search that. The position itself goes no further than that one lookup.
  function nearMe() {
    if (locating) return
    const before = typed.current
    setLocError('')
    if (!('geolocation' in navigator)) { setLocError('This browser can\u2019t share your location. Type your town instead.'); return }
    setLocating(true)
    navigator.geolocation.getCurrentPosition(
      async pos => {
        try {
          const town = await nearestPlace(pos.coords.latitude, pos.coords.longitude)
          if (typed.current !== before) return  // they typed a town while we looked: theirs wins
          setLoc(town)
          go(town)
        } catch (e) {
          setLocError(e instanceof Error ? e.message : 'Couldn\u2019t find your town. Type it instead.')
        } finally {
          setLocating(false)
        }
      },
      err => {
        setLocating(false)
        setLocError(err.code === err.PERMISSION_DENIED
          ? 'Location is turned off for this site. Type your town instead.'
          : 'Couldn\u2019t find your location. Type your town instead.')
      },
      { enableHighAccuracy: false, timeout: 10000, maximumAge: 600000 },
    )
  }

  return (
    <Container size="narrow" className="py-10 sm:py-14">
      <h1 className="sr-only">{location && placeFound ? `Summer camps near ${place}` : 'Search summer camps'}</h1>
      <SearchBar onSubmit={handleReSearch}>
        <SearchField
          label="Where"
          grow
          value={loc}
          onChange={e => setLoc(e.target.value)}
          placeholder="Town, like Providence"
          list="known-towns"
          autoComplete="address-level2"
        />
        <SearchField
          label="Age"
          type="number"
          inputMode="numeric"
          value={ageVal}
          onChange={e => setAgeVal(e.target.value)}
          placeholder="Any"
          min={3}
          max={18}
        />
      </SearchBar>
      <datalist id="known-towns">{towns.map(t => <option key={t} value={t} />)}</datalist>
      <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1 px-2">
        <Button variant="link" size="sm" leadingIcon="near-me" onClick={nearMe} disabled={locating}>
          {locating ? 'Finding your town\u2026' : 'Use my location'}
        </Button>
        {locError && <Text variant="small" tone="muted" role="status">{locError}</Text>}
      </div>

      <div className="mt-10">
        {!location && !loading && (
          // Start from where they are: one tap, the browser asks first. Typing a town still works.
          <EmptyState
            title="Where should we look?"
            description="Use your location, or type your town."
            action={<Button leadingIcon="near-me" onClick={nearMe} disabled={locating}>{locating ? 'Finding your town\u2026' : 'Use my location'}</Button>}
          />
        )}
        {loading && results.length === 0 && <Skeleton rows={4} />}

        {!loading && error && <p className="py-16 text-center text-small text-error">{error}</p>}

        {location && !loading && !error && !placeFound && (
          <EmptyState
            title={`We don\u2019t know \u201c${location}\u201d yet.`}
            description="Pick a town from the list as you type, or use your location. We cover New England, the Chicago area, and parts of New York, New Jersey and Pennsylvania for now."
            action={<Button leadingIcon="near-me" variant="secondary" onClick={nearMe} disabled={locating}>Use my location</Button>}
          />
        )}
        {location && placeFound && !loading && !error && results.length === 0 && (
          <EmptyState
            title={`No camps found near ${place}.`}
            description="Try a nearby town, or leave the age blank."
          />
        )}

        {results.length > 0 && (
          <>
            {/* Say what the list is: when it's full there may be more, so don't claim a total. */}
            <div className="mb-3 flex flex-wrap items-center justify-between gap-x-4 gap-y-2">
              <p className="text-small text-muted">
                {results.length === limit
                  ? `The ${results.length} ${nearest ? 'nearest camps to' : 'best matches near'} ${place}`
                  : `${results.length} camp${results.length !== 1 ? 's' : ''} near ${place}`}
                {age ? ` for age ${age}` : ''}
              </p>
              <div className="flex gap-2" role="radiogroup" aria-label="Order">
                <ChoiceChip type="radio" name="order" checked={!nearest} onChange={() => setSort(false)}>Best match</ChoiceChip>
                <ChoiceChip type="radio" name="order" checked={nearest} onChange={() => setSort(true)}>Nearest</ChoiceChip>
              </div>
            </div>
            <Text variant="small" tone="muted" className="mb-2">
              Details come from each camp&rsquo;s website. A check mark means the camp confirmed them.
            </Text>
            <List>
              {results.map((camp, i) => <CampCard key={camp.id} camp={camp} rank={i + 1} />)}
            </List>
            {results.length === limit && limit < MAX && (
              <div className="mt-6">
                <Button variant="secondary" onClick={() => setLimit(MAX)} disabled={loading}>
                  {loading ? 'Loading more\u2026' : 'Show more camps'}
                </Button>
              </div>
            )}
            <Text variant="small" tone="muted" className="mt-8">
              Want to ask in your own words? <TextLink href="/connect" arrow>Use Bunkcheck in Claude</TextLink>
            </Text>
          </>
        )}
      </div>
    </Container>
  )
}

export default function SearchPage() {
  return (
    <Suspense fallback={<Container className="py-16"><Skeleton rows={4} /></Container>}>
      <SearchResults />
    </Suspense>
  )
}
