import type { Metadata } from 'next'

export const metadata: Metadata = {
  title: 'Sign in | Bunkcheck',
  description: 'Sign in to save your family\u2019s plan. No password: use Google or a link by email.',
}

export default function SigninLayout({ children }: { children: React.ReactNode }) {
  return children
}
