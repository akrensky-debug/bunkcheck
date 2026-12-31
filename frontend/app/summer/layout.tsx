import type { Metadata } from 'next'

export const metadata: Metadata = {
  title: 'Plan your summer | Bunkcheck',
  description: 'See every week of the summer at once, pick camps for the open ones and keep track of what is booked.',
}

export default function SummerLayout({ children }: { children: React.ReactNode }) {
  return children
}
