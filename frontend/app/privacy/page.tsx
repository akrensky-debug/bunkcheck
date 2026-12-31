import type { Metadata } from 'next'
import { LegalPage } from '@/components/LegalPage'
import { COMPANY, PRIVACY_UPDATED, SUPPORT_EMAIL } from '@/lib/site'

// DRAFT for founder and counsel review before the ChatGPT and Claude listings go live.
// Check: the legal entity name, processors list, retention periods, whether request-info
// messages are forwarded to camps, and state-law notices (e.g. California, Connecticut).

export const metadata: Metadata = {
  title: 'Privacy Policy | Bunkcheck',
  description: 'What Bunkcheck collects, why, who we share it with, and how to delete it.',
}

export default function PrivacyPage() {
  return (
    <LegalPage title="Privacy Policy" updated={PRIVACY_UPDATED}>
      <p>
        Bunkcheck is made by {COMPANY} (&quot;we&quot;). It helps parents find and plan kids&apos; summer
        camps. This policy explains what we collect, why, who we share it with, and the choices you have.
        We collect as little as we can, we never sell personal information, and we don&apos;t show ads.
      </p>

      <h2>Bunkcheck in ChatGPT and Claude</h2>
      <p>
        When you use Bunkcheck inside ChatGPT or Claude, the assistant sends us only the search
        details it fills in for you: a town, a child&apos;s age, interests, dates, budget and needs such
        as extended care. We use them to return camps. We do not receive your conversation, your name,
        your email or your account with OpenAI or Anthropic, and we don&apos;t ask for them.
      </p>
      <ul>
        <li>Searches that find nothing are saved anonymously (town, ages, interests, weeks, budget) so we know where to add camps.</li>
        <li>Our servers keep standard request logs, including IP addresses, for security and rate limiting.</li>
        <li>Links back to Bunkcheck are tagged with where you came from (for example, <code>utm_source=chatgpt</code>) so we can count visits. They carry no personal details beyond the search you asked for.</li>
        <li>OpenAI and Anthropic handle your conversations under their own privacy policies.</li>
      </ul>

      <h2>On the Bunkcheck website</h2>
      <ul>
        <li><strong>Your first look.</strong> The town and ages you pick on our home page stay in your browser. We use them to find camps and don&apos;t keep them. If you then open the planner, ask the assistant or sign in, we save them to your family profile so you don&apos;t have to type them again.</li>
        <li><strong>Planning chat and family profile.</strong> What you tell the planner (your town, your kids&apos; first names, ages and interests, dates, trips, budget and notes) is stored as your family profile and calendar so it can plan with you. Chat messages are processed by Anthropic&apos;s Claude model to produce answers.</li>
        <li><strong>Account.</strong> You can sign in with a link we email you, or with Google. Either way we store your email address to keep your family attached to your account. If you use Google, Google tells us your name, your email address and your profile picture; we ask for nothing else from your Google account, and we can&apos;t see your Google password, contacts, calendar or email.</li>
        <li><strong>Info kit.</strong> Details you add to the info kit (contacts, pickups, insurance, medical notes) are encrypted before storage, are never sent to the AI model, and are shared only through links you create, which you can revoke. Every opening of a shared link is logged so you can see it.</li>
        <li><strong>Your calendar link.</strong> You can connect your plan to Google, Apple or Outlook with a private link. A parent&apos;s link shows your kids&apos; first names, your family calendar, your household jobs, your trips, and the camps you&apos;ve picked but not booked. Links for caregivers and view-only members leave out your trips and the camps you haven&apos;t booked. Anyone with a link can see what it shows, so keep yours private. If you connect it, the calendar service you choose receives those details. You can reset the link at any time.</li>
        <li><strong>Sharing your plan with friends.</strong> You can make a link that shows the camps and weeks on your summer plan. It never shows your kids&apos; names or ages, your town, your notes or the weeks you&apos;re away. Anyone with the link can open it, so share it with people you trust. It stops after 90 days, or when you turn it off.</li>
        <li><strong>The waiting list.</strong> If you join the line to hear when Bunkcheck opens in your state, we keep your email address, your state and, if you give them, your town and your kids&apos; ages. We use them to tell you when your state opens and to decide where to open next. Email us to be taken off.</li>
        <li><strong>Registration alerts.</strong> If you ask us to email you when a camp&apos;s registration opens, we keep your email address and which camp, nothing else. Nothing is sent until you confirm, and every email has a link to stop it.</li>
        <li><strong>Your location.</strong> If you tap &ldquo;Use my location&rdquo; on camp search, your browser asks first, then sends us your position rounded to within about half a mile. We turn it into the nearest town and search there. We don&apos;t store the position. &ldquo;How far from me?&rdquo; on a camp&apos;s page works the same way. Your browser remembers the last town you searched, so camp pages can show the distance; we use the town&apos;s name to work out the miles and don&apos;t keep it.</li>
        <li><strong>Usage.</strong> We record page views and actions with a random session identifier stored in your browser, to improve the site.</li>
      </ul>

      <h2>Children</h2>
      <p>
        Bunkcheck is for parents and guardians. It is not directed to children, and we do not knowingly
        collect information from children under 13. Information about a child is provided by their
        parent or guardian, who can view or delete it at any time.
      </p>

      <h2>Who we share it with</h2>
      <p>We use service providers to run Bunkcheck, under contracts that limit their use of the data:</p>
      <ul>
        <li>Supabase (database and sign-in), Railway (servers) and Vercel (website hosting)</li>
        <li>Google, if you choose to sign in with Google</li>
        <li>Anthropic (the AI model behind the planning chat)</li>
        <li>Resend (email)</li>
      </ul>
      <p>
        We share information with a camp only when you ask us to, and with authorities only when the
        law requires it. If {COMPANY} is acquired, this policy continues to apply to information collected under it.
      </p>

      <h2>Your choices</h2>
      <ul>
        <li>Download everything we hold about your family as one file, from the info kit page.</li>
        <li>Delete everything from the info kit page, or email us and we will do it. That removes your family profile, calendar, conversations, info kit, registration alerts and sign-in account. If you also belong to another family&apos;s household, your account and alerts stay so you can keep using Bunkcheck.</li>
        <li>If a camp already received a question you sent through Bunkcheck, we keep a record that it arrived, for the camp&apos;s billing, without your question, your name or your contact details.</li>
        <li>Reset your private calendar link at any time; the old one stops working.</li>
        <li>Revoke any info kit share link, or turn off your friend link, at any time.</li>
        <li>Ask us what we hold about you, or ask us to correct it, at <a href={`mailto:${SUPPORT_EMAIL}`}>{SUPPORT_EMAIL}</a>.</li>
      </ul>

      <h2>Keeping it safe and how long we keep it</h2>
      <p>
        Data is encrypted in transit, and info kits are also encrypted at rest with a key held separately
        from the database. We keep family information while your family exists on Bunkcheck and delete
        it when you delete it. A family that was never saved to an account is removed after 30 days
        without activity, or after one day if nothing was added to it. Anonymous search statistics and server logs are kept to run and improve the service.
      </p>

      <h2>Changes and contact</h2>
      <p>
        If we change this policy we will update the date above, and tell signed-in parents about material
        changes. Questions: <a href={`mailto:${SUPPORT_EMAIL}`}>{SUPPORT_EMAIL}</a>.
      </p>
    </LegalPage>
  )
}
