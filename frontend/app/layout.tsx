import type { Metadata, Viewport } from 'next'
import localFont from 'next/font/local'
import './fonts.css'
import './globals.css'
import AccountLink from '@/components/AccountLink'
import PageViews from '@/components/PageViews'
import { HANDRAISER_HOSTS } from '@/lib/site-mode'
import { SITE_URL } from '@/lib/site'

// Figtree's Latin subset, served from the repo so the build never downloads fonts.
// One variable file (weights 300 to 900, from Google Fonts v9). Licence served at
// /fonts/Figtree-OFL.txt: the subset keeps the copyright and the licence's address but not
// its text, and OFL section 2 asks for the text with every copy.
const figtree = localFont({
  src: './fonts/figtree-latin.woff2',
  weight: '700 800',
  variable: '--font-display',
  display: 'swap',
})

export const metadata: Metadata = {
  // Makes canonical and Open Graph links absolute. Without it they render as bare paths.
  metadataBase: new URL(SITE_URL),
  title: 'Bunkcheck: the summer camp planner for busy parents',
  description: 'Find summer camps in New England, line up your weeks and get an email before registration opens. An AI planner built by parents.',
  applicationName: 'Bunkcheck',
  // favicon.ico, icon.svg and apple-icon.png in app/ are wired automatically by Next;
  // /icon.png is the 512 px app icon the assistant apps also point at.
  icons: { icon: '/icon.png', apple: '/icon.png' },
  openGraph: {
    title: 'Bunkcheck: the summer camp planner for busy parents',
    description: 'Find summer camps in New England, line up your weeks and get an email before registration opens. An AI planner built by parents.',
    siteName: 'Bunkcheck',
    type: 'website',
  },
}

export const viewport: Viewport = {
  themeColor: '#F7F5F0', // ui-check-ignore: metadata needs a literal; matches --bg
}

// Marks <html> on a hand-raiser host. The host list is fixed at build time.
const HANDRAISER_SCRIPT = `(function(){if(${JSON.stringify(HANDRAISER_HOSTS)}.indexOf(location.hostname)>-1)document.documentElement.setAttribute('data-handraiser','')})()`

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={figtree.variable}>
      <head>
        {/* Atkinson Hyperlegible Next (body) is served from public/fonts; rules in fonts.css.
            next/font/local can't split a font by character, so it isn't used for this one.
            Preload the face every page needs first. Figtree preloads through next/font. */}
        <link rel="preload" href="/fonts/atkinson-hyperlegible-next-latin-400-normal.woff2" as="font" type="font/woff2" crossOrigin="anonymous" />
        {/* On a hand-raiser host (lib/site-mode.ts) the app's own links are hidden. Set before first
            paint, so pages stay static and nothing flickers. The rule is in globals.css. */}
        <script dangerouslySetInnerHTML={{ __html: HANDRAISER_SCRIPT }} />
      </head>
      <body className="min-h-dvh flex flex-col">
        <PageViews />
        <header className="chrome sticky top-0 z-50 border-b bg-bg/90 backdrop-blur">
          <div className="mx-auto flex h-16 max-w-wide items-center justify-between gap-4 px-4 sm:px-6">
            <a href="/" className="hit flex shrink-0 items-center" aria-label="Bunkcheck home">
              {/* Phones get the mark alone: the full lockup and three links need about 423px. */}
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img src="/brand/bunkcheck-icon.svg" alt="Bunkcheck" width={28} height={28} className="h-7 w-7 sm:hidden" />
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img
                src="/brand/bunkcheck-lockup-light-small.svg"
                alt="Bunkcheck"
                width={160}
                height={28}
                className="hidden h-7 w-auto sm:block"
              />
            </a>
            <nav aria-label="Main" className="flex items-center gap-4 text-small font-semibold sm:gap-7">
              <a href="/summer" data-app-only className="py-3 text-muted transition-colors hover:text-ink whitespace-nowrap">Plan your summer</a>
              <a href="/search" data-app-only className="py-3 text-muted transition-colors hover:text-ink whitespace-nowrap">
                <span className="sm:hidden">Camps</span>
                <span className="hidden sm:inline">Browse camps</span>
              </a>
              <a href="/connect" data-app-only className="hidden py-3 text-muted transition-colors hover:text-ink whitespace-nowrap md:inline">Use in Claude</a>
              <a href="/operators" data-public-nav className="hidden py-3 text-muted transition-colors hover:text-ink whitespace-nowrap sm:inline">For camps</a>
              <span data-app-only><AccountLink /></span>
            </nav>
          </div>
        </header>
        {/* At least a screen tall, so a page that's still loading never pulls the footer up into
            view and then shoves it off again when its content arrives. */}
        <main className="min-h-page flex-1 animate-fade">{children}</main>
        <footer className="mt-24 border-t border-line">
          <div className="mx-auto flex max-w-wide flex-col gap-10 px-4 py-12 text-small sm:px-6 md:flex-row md:justify-between">
            <div>
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img
                src="/brand/bunkcheck-lockup-light-small.svg"
                alt="Bunkcheck"
                width={160}
                height={28}
                className="mb-3 h-6 w-auto"
              />
              <p className="text-muted">The summer camp planner for busy parents.</p>
            </div>
            <div className="grid grid-cols-2 gap-x-12 gap-y-8 sm:grid-cols-3">
              <FooterColumn appOnly title="Parents" links={[['/#ask', 'Ask a question'], ['/summer', 'Plan your summer'], ['/search', 'Browse camps'], ['/connect', 'Use Bunkcheck in Claude']]} />
              <FooterColumn title="Camps" links={[['/operators', 'For camps'], ['/operators/submit', 'List your camp'], ['/operators/claim', 'Claim your listing']]} />
              <FooterColumn title="Help" links={[['/support', 'Support'], ['/ranking', 'How we rank'], ['/privacy', 'Privacy'], ['/terms', 'Terms']]} />
            </div>
          </div>
        </footer>
      </body>
    </html>
  )
}

function FooterColumn({ title, links, appOnly = false }: { title: string; links: Array<[string, string]>; appOnly?: boolean }) {
  return (
    <div className="flex flex-col" {...(appOnly ? { 'data-app-only': '' } : {})}>
      <p className="mb-1 font-semibold text-ink">{title}</p>
      {/* 44px rows, Apple's minimum tap target: stacked 22px apart, a thumb hit the neighbour. */}
      {links.map(([href, label]) => (
        <a key={href} href={href} className="flex min-h-11 items-center text-muted transition-colors hover:text-ink">{label}</a>
      ))}
    </div>
  )
}
