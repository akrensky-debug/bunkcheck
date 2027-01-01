'use client'

import { createClient, type Session, type SupabaseClient } from '@supabase/supabase-js'
import { useEffect, useState } from 'react'

// The campfinder project's public sign-in settings. Both are public by design: the publishable
// key ships to every browser and, with row-level security on every table and no policies, can
// read or write nothing. Only the backend (secret key, on Railway) touches data. Env vars
// override these, e.g. for a local Supabase; scripts/check-public-env.mjs stops a build whose
// NEXT_PUBLIC_SUPABASE_ANON_KEY is anything but a public key. The legacy anon JWT was disabled
// on 13 November 2026.
const URL = process.env.NEXT_PUBLIC_SUPABASE_URL || 'https://cdzzmyambonhkhsoltfw.supabase.co'
const ANON = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY || 'sb_publishable_QAmo8CV7uhTXMlRV48sCNQ_8sc88Vjg'

let client: SupabaseClient | null = null

/** Browser Supabase client for sign-in only. Null when sign-in isn't configured. */
export function supabase(): SupabaseClient | null {
  if (!URL || !ANON) return null
  if (!client) client = createClient(URL, ANON, { auth: { persistSession: true, detectSessionInUrl: true } })
  return client
}

export async function authHeaders(): Promise<Record<string, string>> {
  const sb = supabase()
  if (!sb) return {}
  const { data } = await sb.auth.getSession()
  return data.session ? { Authorization: `Bearer ${data.session.access_token}` } : {}
}

/** Supabase's errors, in our words. Its own ("For security purposes, you can only request this after
 *  19 seconds") tell a parent nothing she can use. */
function linkProblem(error: { code?: string; status?: number }): string {
  if (error.code === 'over_email_send_rate_limit') return 'We just sent you a link. Check your email, and your spam folder. If it isn\u2019t there, try again in a minute.'
  if (error.status === 429) return 'That\u2019s a lot of tries in a short time. Wait a few minutes, then try again.'
  if (error.code === 'email_address_invalid' || error.code === 'validation_failed') return 'That email looks like it\u2019s missing something. Check it and try again.'
  return 'We couldn\u2019t send the link. Try again in a minute.'
}

/** A sign-in that failed on the way back (a used or expired link, or a cancelled Google sign-in) comes
 *  home with the reason in the address. Says it in our words and clears it. Null when there is none. */
export function returnProblem(): string | null {
  const back = new URLSearchParams(window.location.hash.slice(1) || window.location.search)
  if (!back.get('error') && !back.get('error_code')) return null
  window.history.replaceState(null, '', window.location.pathname)
  return back.get('error_code') === 'otp_expired'
    ? 'That sign-in link was already used or has expired. Enter your email and we\u2019ll send a new one.'
    : 'That didn\u2019t sign you in. Try again, or use your email.'
}

/** Email sign-in link. Returns an error message, or null on success. */
export async function sendSignInLink(email: string, returnPath = '/signin'): Promise<string | null> {
  const sb = supabase()
  if (!sb) return 'Sign-in is not set up yet.'
  const { error } = await sb.auth.signInWithOtp({
    email,
    options: { emailRedirectTo: `${window.location.origin}${returnPath}` },
  })
  return error ? linkProblem(error) : null
}

/** Continue with Google. Leaves the page for Google and comes back to returnPath signed in.
 *  Returns an error message, or null when the browser is on its way to Google. */
export async function signInWithGoogle(returnPath = '/signin'): Promise<string | null> {
  const sb = supabase()
  if (!sb) return 'Sign-in is not set up yet.'
  const { error } = await sb.auth.signInWithOAuth({
    provider: 'google',
    options: { redirectTo: `${window.location.origin}${returnPath}` },
  })
  return error ? error.message : null
}

/** Sign in with Apple. Built, but off until Andrew's Apple Developer account exists (issue 203):
 *  the button says "coming soon" until NEXT_PUBLIC_APPLE_SIGNIN=on is set on Vercel. */
export const APPLE_SIGNIN_ON = process.env.NEXT_PUBLIC_APPLE_SIGNIN === 'on'

export async function signInWithApple(returnPath = '/signin'): Promise<string | null> {
  const sb = supabase()
  if (!sb) return 'Sign-in is not set up yet.'
  const { error } = await sb.auth.signInWithOAuth({
    provider: 'apple',
    options: { redirectTo: `${window.location.origin}${returnPath}` },
  })
  return error ? error.message : null
}

/** Whether Google sign-in is switched on in Supabase (its public settings say so). The button
 *  appears by itself once it is, with no new deploy. */
export async function googleEnabled(): Promise<boolean> {
  try {
    const res = await fetch(`${URL}/auth/v1/settings`, { headers: { apikey: ANON } })
    return res.ok && Boolean((await res.json())?.external?.google)
  } catch {
    return false
  }
}

export async function signOut() {
  await supabase()?.auth.signOut()
}

let leaving = false

/** True once a parent chose to sign out, so a private page doesn't send her to sign in again. */
export function isLeaving() {
  return leaving
}

/** Sign out and go to the home page. The full load also clears her family from the page's memory. */
export async function signOutHome() {
  leaving = true
  try { await signOut() } finally { window.location.assign('/') }
}

/** Current session; undefined while loading. */
export function useSession(): Session | null | undefined {
  const [session, setSession] = useState<Session | null | undefined>(undefined)
  useEffect(() => {
    const sb = supabase()
    if (!sb) { setSession(null); return }
    sb.auth.getSession().then(({ data }) => setSession(data.session))
    const { data } = sb.auth.onAuthStateChange((_e, s) => setSession(s))
    return () => data.subscription.unsubscribe()
  }, [])
  return session
}
