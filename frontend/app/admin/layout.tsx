import type { Metadata } from 'next'

// Admins only. Keep it out of search, and keep its address out of Referer headers.
export const metadata: Metadata = {
  title: 'Admin | Bunkcheck',
  robots: { index: false, follow: false },
  referrer: 'no-referrer',
}

export default function AdminLayout({ children }: { children: React.ReactNode }) {
  return children
}
