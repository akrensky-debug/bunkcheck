import type { Metadata } from 'next'

export const metadata: Metadata = {
  title: 'Your registrations | Bunkcheck',
  description: 'The camps you have booked or are waiting on, with dates and what is left to do.',
}

export default function RegistrationsLayout({ children }: { children: React.ReactNode }) {
  return children
}
