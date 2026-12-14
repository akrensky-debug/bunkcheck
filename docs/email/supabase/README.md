# Supabase sign-in emails

Supabase sends Bunkcheck's sign-in emails from templates set in its dashboard, not from our
code. These two files are those templates in the shared email layout (issue #199). They're built
by `python -m campfinder.emails.supabase`; edit that file, not the HTML, then run it again.

The site signs people in only with an emailed link (`signInWithOtp` in `frontend/lib/auth.ts`),
so two templates are in use:

| Template in Supabase | Sent when | Subject | File |
|---|---|---|---|
| Magic Link | Someone with an account asks to sign in | Your Bunkcheck sign-in link | `magic-link.html` |
| Confirm signup | Someone signs in for the first time, if email confirmation is on | Confirm your email for Bunkcheck | `confirm-signup.html` |

Nothing on the site changes an email address or sets a password, so the other templates are never
sent. Leave them as they are.

## Paste them in

1. Open the templates page for the Bunkcheck project:
   https://supabase.com/dashboard/project/cdzzmyambonhkhsoltfw/auth/templates
2. Choose **Magic Link**.
3. Set the subject to `Your Bunkcheck sign-in link`.
4. Open [`magic-link.html`](magic-link.html), choose Raw, copy all of it, and paste it in place of
   the whole message body. Keep `{{ .ConfirmationURL }}` exactly as it is; Supabase fills in the link.
5. Save.
6. Choose **Confirm signup** and do steps 3 to 5 with the subject `Confirm your email for Bunkcheck`
   and [`confirm-signup.html`](confirm-signup.html).
7. Check it: sign in on the site with your own address and open the email on your phone. It should
   look like the other Bunkcheck emails, and the button should sign you in.

To undo, Supabase's original templates are in its docs:
https://supabase.com/docs/guides/local-development/customizing-email-templates
