# Registration alerts

"Email me when registration opens", on every camp page. Any parent, no account.

## What a parent sees

1. On the camp page, a Registration box shows the opening date if our team has checked it
   against the camp's site, or says we don't have it yet. Under it: an email box.
2. They get one email with a confirm link. Nothing else comes until they click it and press
   Confirm on `/alerts/{token}`. Opening the link changes nothing, so mail scanners can't
   confirm for them.
3. After that, at most three emails per opening date:
   - **announced**: the date is known and more than a day away
   - **opens soon**: it opens today or tomorrow
   - **open now**: it has opened (in the last 36 hours) and hasn't closed

   A camp that gives a day and no time is stored as midnight Eastern. We don't know the hour, so
   we never say it's open that day: the last email goes at 7am and says "opens today", and the
   camp page, calendar and planner say the same until the day is over (`surely_open` in
   `campfinder/booking/service.py`, `surelyOpen` in `frontend/lib/booking.ts`).

   If the camp moves the date, the new date is news again. Several camps due for the same
   address go in one email.
4. Every email has a "Stop alerts" link for each camp. Stopping is final for that link; signing up
   again on the camp page starts over with a new confirm email.

## Hearts (2 December 2026)

The heart on a camp page and on the [registration calendar](../frontend/app/registration-dates/page.tsx)
is the same alert with less typing (`campfinder/alerts/hearts.py`):

1. The first heart on a device asks for an email and sends the normal confirm email.
2. Confirming returns a key (`heart_key`) that the confirm page keeps in the browser. We keep only
   its SHA-256 in `heart_keys` (migration 0049).
3. With the key, a heart is one tap: `PUT /hearts/{camp_id}` makes a confirmed alert for that
   address, `DELETE` stops it, `GET /hearts` lists them. The emails, limits and stop links are the
   alert job's, unchanged, and each email links to `/register/{camp}` to get ready.

A key in another browser does nothing for this one: a new device starts with one confirm email.

## Trust rules

- Only dates from a **verified** `registration_windows` row trigger an alert, and only
  verified dates show on the alert page.
- We keep the email address, the camp (and session, if chosen), and when it was confirmed or
  stopped. No name, no child, no family record. Signing up while signed in doesn't link the
  alert to the family.
- The sign-up endpoint answers `202 {"status": "check_email"}` whether the address is new,
  pending, already on, or over the limit, so it can't be used to learn who signed up.
- Limits: one confirm email per alert per hour; at most 10 unconfirmed sign-ups per address
  per day; confirm links expire after 7 days.
- Not on the MCP server or the Activity API. The only public number is how many confirmed
  addresses are waiting (`alerts_waiting` on `GET /camps/{id}/registration`), which the
  camp page shows once it's more than one, and the owner confirmation email mentions.

## Running it

Tables: `migrations/0011_registration_alerts.sql` (`registration_alerts`,
`registration_alert_sends`), RLS on, backend only.

Run the job **hourly** so "open now" lands close to the opening. Announcements and "opens
soon" wait until 7am in `REMINDER_TZ` (default America/New_York); "open now" goes out at once.

```bash
python -m campfinder.alerts --dry-run                       # what would go out now
python -m campfinder.alerts --dry-run --now 2027-01-12T14:05:00+00:00
python -m campfinder.alerts                                 # send
```

Or from a scheduler: `POST /api/v1/internal/registration-alerts/run` with header
`X-Cron-Secret: $BOOKING_CRON_SECRET` (404 unless set), optional `?dry_run=true&at=...`.

Email goes through the shared mailer: nothing is sent unless `EMAIL_MODE=resend` and
`RESEND_API_KEY` are set. In `log` mode nothing is recorded as sent, so the first run after
email is switched on sends what's due.

## Where the dates come from

Two places write `registration_windows`:

1. **The owner**, in a confirmation reply (`campfinder/owners/season.py`). Those rows are
   verified, and their notes start "From the owner".
2. **Us, from the camp's own site.** `data/registration/windows.json` has one row per camp and
   season, with the page URL, the page's exact words, and the date it was read. A row is
   verified in one of two ways, and its notes say which. A person checked it against the page:
   `verified_by` is their name. Or a session re-read the page and Andrew approved it by merging:
   `verified_by` is "Bunkcheck". Both set `verified_on`. Never put a person's name on a check
   they didn't do.

To load a change, regenerate it as a new migration. Railway applies it on the next deploy:

```bash
python -m campfinder.seed.registration_windows --check
python -m campfinder.seed.registration_windows --sql migrations/NNNN_registration_windows.sql
```

The migration loads every row. Unverified dates stay off the camp page and send no alerts,
but the owner sees them in the confirmation email as "(not checked)" and can confirm or
correct them. Loading again updates the same rows (ids are uuid5 of slug and season). It
never overwrites an owner's date, and it skips a camp that already has another camp-wide
window for the season.

## Endpoints

| | |
|---|---|
| `POST /camps/{camp_id}/registration/alerts` | `{email, session_id?}` → 202. Sends the confirm email |
| `GET /registration-alerts/{token}` | Camp, status (`pending`, `on`, `stopped`, `expired`), masked email, checked date |
| `POST /registration-alerts/{token}/confirm` | Start alerts. 410 if the link expired |
| `POST /registration-alerts/{token}/stop` | Stop alerts for this camp |
| `POST /internal/registration-alerts/run` | The job, behind the cron secret |
