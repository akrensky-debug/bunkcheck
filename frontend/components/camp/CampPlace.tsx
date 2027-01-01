'use client'

import { useEffect, useState } from 'react'
import { campDistance, nearestPlace, type CampDetail, type CampDistance } from '@/lib/api'
import { track } from '@/lib/analytics'
import { miles } from '@/lib/format'
import { lastTown, rememberTown } from '@/lib/town'
import { Button, Icon, Text, TextLink } from '@/components/ui'

/**
 * Where the camp is, at the top of its page: a small map, how far it is from the town this parent
 * last searched, and the address. Without a street address we could place, the map shows the town
 * with no pin and says so, because a pin in the wrong spot is worse than none.
 */
export default function CampPlace({ camp }: { camp: CampDetail }) {
  const [distance, setDistance] = useState<CampDistance | null>(null)
  const [busy, setBusy] = useState(false)
  const [problem, setProblem] = useState('')
  const [mapFailed, setMapFailed] = useState(false)
  const point = camp.map_point
  const ref = camp.slug || camp.id
  const exact = !!point?.exact

  useEffect(() => {
    const town = lastTown()
    // A town we can't measure from just leaves the button showing.
    if (town && point) campDistance(ref, town).then(setDistance).catch(() => {})
  }, [ref, !!point])  // eslint-disable-line react-hooks/exhaustive-deps

  if (!point) return null
  const town = `${camp.city}, ${camp.state}`
  const address = camp.street_address ? `${camp.street_address}, ${town}` : town
  const directions = `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(`${camp.street_address ? '' : `${camp.name}, `}${address} ${camp.zip ?? ''}`.trim())}`

  // The browser asks first. Its position is rounded and used once, to find the nearest town.
  function fromHere() {
    setProblem('')
    if (!('geolocation' in navigator)) { setProblem('This browser can\u2019t share your location.'); return }
    setBusy(true)
    navigator.geolocation.getCurrentPosition(
      async pos => {
        try {
          const near = await nearestPlace(pos.coords.latitude, pos.coords.longitude)
          rememberTown(near)
          setDistance(await campDistance(ref, near))
          track('camp_distance', { from: 'location' })
        } catch (e) {
          setProblem((e as Error).message)
        } finally {
          setBusy(false)
        }
      },
      () => { setBusy(false); setProblem('Location is turned off for this site. Search your town and we\u2019ll use that.') },
      { enableHighAccuracy: false, timeout: 10000, maximumAge: 600000 },
    )
  }

  return (
    <div className="mb-5 flex items-start gap-4">
      {!mapFailed && (
        <a href={directions} target="_blank" rel="noopener noreferrer" aria-label={`Open ${address} in Google Maps`}
          onClick={() => track('camp_map', { exact })}
          className="press relative block h-24 w-32 shrink-0 overflow-hidden rounded-md border border-line bg-tint sm:h-36 sm:w-48">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src={`/camps/${encodeURIComponent(ref)}/map?at=${point.lat},${point.lng}`} alt="" width={384} height={288}
            className="h-full w-full object-cover" onError={() => setMapFailed(true)} />
          {exact && (
            // The pin's tip sits on the middle of the map.
            <Icon name="pin" size={24} className="absolute left-1/2 top-1/2 -translate-x-1/2 -translate-y-full text-ink" />
          )}
        </a>
      )}
      <div className="min-w-0 space-y-1">
        {distance ? (
          <p className="font-semibold text-ink">
            {miles(distance.miles)} from {distance.from_town}
            <span className="block text-caption font-normal text-muted">In a straight line{exact ? '' : ', to the middle of town'}</span>
          </p>
        ) : (
          <Button variant="link" size="sm" leadingIcon="near-me" onClick={fromHere} disabled={busy}>
            {busy ? 'Finding your town\u2026' : 'How far from me?'}
          </Button>
        )}
        {problem && <Text variant="small" tone="muted" role="status">{problem}</Text>}
        <p className="text-small text-ink">{address}</p>
        {!exact && <Text variant="caption" tone="muted">{camp.street_address ? 'We couldn\u2019t place this address, so the map shows the town.' : 'We don\u2019t have the address, so the map shows the town.'}</Text>}
        <TextLink href={directions} external className="hit text-small">{camp.street_address ? 'Directions' : 'Look it up'}</TextLink>
        <Text variant="caption" tone="muted">Map: U.S. Geological Survey</Text>
      </div>
    </div>
  )
}
