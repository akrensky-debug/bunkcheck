'use client'

import { useEffect } from 'react'
import { usePathname } from 'next/navigation'
import { trackPageView } from '@/lib/analytics'

/** Records one page view per page opened. Which pages count: lib/page-path.js. Draws nothing. */
export default function PageViews() {
  const pathname = usePathname()
  useEffect(() => { trackPageView(pathname) }, [pathname])
  return null
}
