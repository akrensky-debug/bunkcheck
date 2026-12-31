import type { Metadata } from 'next'

export const metadata: Metadata = {
  title: 'Your family\u2019s info kit | Bunkcheck',
  description: 'Keep allergies, pickup people and emergency contacts in one private place, ready for camp forms.',
}

export default function KitLayout({ children }: { children: React.ReactNode }) {
  return children
}
