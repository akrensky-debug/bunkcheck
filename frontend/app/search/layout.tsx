import type { Metadata } from 'next'

export const metadata: Metadata = {
  title: 'Search summer camps | Bunkcheck',
  description: 'Find summer camps near your town in New England by age, distance, dates and price.',
}

export default function SearchLayout({ children }: { children: React.ReactNode }) {
  return children
}
