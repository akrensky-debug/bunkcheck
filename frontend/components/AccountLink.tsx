'use client'

import { useEffect, useRef } from 'react'
import type { Session } from '@supabase/supabase-js'
import { signOut, supabase, useSession } from '@/lib/auth'
import { Icon } from '@/components/ui'

const ITEMS = [
  { href: '/household', label: 'Household' },
  { href: '/registrations', label: 'Registrations' },
  { href: '/kit', label: 'Info kit' },
]

/** The name to greet a parent by: Google's first name, else the start of their email address.
 *  Email-link sign-ins carry no name. */
export function accountName(session: Session): string {
  const meta = session.user.user_metadata ?? {}
  const full = String(meta.given_name || meta.full_name || meta.name || '').trim()
  if (full) return full.split(/\s+/)[0]
  return (session.user.email ?? '').split('@')[0] || 'Your account'
}

/** "Sign in", or once signed in the parent's initial and name, opening the family pages. */
export default function AccountLink() {
  const session = useSession()
  const menu = useRef<HTMLDetailsElement>(null)

  // Close the menu on outside click or Escape.
  useEffect(() => {
    const close = (e: Event) => {
      const el = menu.current
      if (!el?.open) return
      if (e instanceof KeyboardEvent ? e.key === 'Escape' : !el.contains(e.target as Node)) el.open = false
    }
    document.addEventListener('click', close)
    document.addEventListener('keydown', close)
    return () => { document.removeEventListener('click', close); document.removeEventListener('keydown', close) }
  }, [])

  if (!supabase()) return null
  // While the session loads, hold the space of the initial so the nav doesn't jump.
  if (session === undefined) return <span aria-hidden="true" className="block h-8 w-8" />
  if (!session) {
    return <a href="/signin" className="hit py-3 text-small font-semibold text-ink hover:text-muted transition-colors whitespace-nowrap">Sign in</a>
  }

  const name = accountName(session)
  return (
    <details ref={menu} className="relative">
      <summary
        aria-label={`${name}, your account`}
        className="press flex cursor-pointer list-none items-center gap-2 rounded-pill py-1 pl-1 pr-2.5 text-small font-semibold text-ink transition-colors hover:bg-tint [&::-webkit-details-marker]:hidden"
      >
        <span aria-hidden="true" className="flex h-8 w-8 shrink-0 items-center justify-center rounded-pill bg-accent font-display text-small text-accent-ink">
          {name.charAt(0).toUpperCase()}
        </span>
        <span className="max-w-20 truncate sm:max-w-40">{name}</span>
        <Icon name="chevron-down" size={14} className="hidden sm:block" />
      </summary>
      <div className="absolute right-0 top-full mt-2 w-60 rounded-md border border-line bg-surface py-1.5 shadow-soft">
        <p className="border-b border-line px-4 pb-2.5 pt-1.5 text-caption text-muted">
          Signed in as <span className="block truncate text-small font-semibold text-ink">{session.user.email}</span>
        </p>
        <div className="py-1">
          {ITEMS.map(i => (
            <a key={i.href} href={i.href} className="block px-4 py-2 text-small text-ink hover:bg-tint transition-colors">{i.label}</a>
          ))}
        </div>
        <button
          type="button"
          onClick={() => signOut().then(() => window.location.assign('/'))}
          className="block w-full border-t border-line px-4 pb-1 pt-2.5 text-left text-small text-muted hover:text-ink transition-colors"
        >
          Sign out
        </button>
      </div>
    </details>
  )
}
