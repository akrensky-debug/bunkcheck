import type { Metadata } from 'next'

export const metadata: Metadata = {
  title: 'Your household | Bunkcheck',
  description: 'Who helps with camp, who does what, and the family calendar.',
}

export default function HouseholdLayout({ children }: { children: React.ReactNode }) {
  return children
}
