'use client'

import { useState } from 'react'
import { track } from '@/lib/analytics'
import { weekLink, weekMessage } from '@/lib/share-week'
import { Button, Text } from '@/components/ui'

/**
 * "Is anyone going this week?" for one week of a camp. It never carries a name or anything about
 * the family: only the camp, the week and a link. On a phone it opens the phone's own share sheet
 * (Facebook, a group text, WhatsApp) with the message; elsewhere it offers Facebook, which takes
 * the link and shows its preview, and a copy of the message to paste into a group.
 */
export default function ShareWeek({ campName, campPath, day }: { campName: string; campPath: string; day: string }) {
  const [open, setOpen] = useState(false)
  const [copied, setCopied] = useState(false)
  const url = weekLink(campPath, day)
  const message = weekMessage(campName, day)

  async function share() {
    track('week_share', { step: 'open' })
    const nav = typeof navigator !== 'undefined' ? navigator : null
    if (nav?.share && window.matchMedia?.('(pointer: coarse)').matches) {
      try {
        await nav.share({ text: message, url })
        track('week_share', { channel: 'device' })
        return
      } catch {
        return   // the parent closed the share sheet
      }
    }
    setOpen(o => !o)
  }

  async function copy() {
    try {
      await navigator.clipboard.writeText(`${message} ${url}`)
      setCopied(true)
      track('week_share', { channel: 'copy' })
    } catch {
      setCopied(false)
    }
  }

  return (
    <div className="mt-2">
      <Button variant="link" size="sm" leadingIcon="share" onClick={share} aria-expanded={open}>Share this week</Button>
      {open && (
        <div className="mt-2 max-w-measure space-y-2 rounded-md border border-line bg-surface p-3">
          <Text variant="small">&ldquo;{message}&rdquo;</Text>
          <div className="flex flex-wrap items-center gap-x-5 gap-y-2 text-small">
            <Button
              variant="link"
              size="sm"
              leadingIcon="facebook"
              href={`https://www.facebook.com/sharer/sharer.php?u=${encodeURIComponent(url)}`}
              external
              onClick={() => {
                // Facebook opens an empty post with the link's preview; the message goes on the clipboard to paste.
                navigator.clipboard?.writeText(message).then(() => setCopied(true)).catch(() => {})
                track('week_share', { channel: 'facebook' })
              }}
            >
              Share on Facebook
            </Button>
            <Button variant="link" size="sm" leadingIcon={copied ? 'check' : 'copy'} onClick={copy}>{copied ? 'Copied' : 'Copy the message'}</Button>
          </div>
          {copied && <Text variant="small" tone="muted">The message is copied. Paste it into your post.</Text>}
          <Text variant="caption" tone="muted">
            Only the camp, the week and a link. No names or anything about your family.
          </Text>
        </div>
      )}
    </div>
  )
}
