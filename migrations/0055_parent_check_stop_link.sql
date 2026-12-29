-- Parent checks, step 3: the email back to a parent carries "Stop emails about my answers".
-- The confirm link's token is stored only as a hash and changes with each confirm email, so it
-- can't be put in a later email. This is a second, lasting link that can do one thing: delete
-- the address. It can't confirm an answer or show one. Kept in the clear, as
-- registration_alerts.token is, because the same email has to carry it every time.

ALTER TABLE parent_reporters ADD COLUMN IF NOT EXISTS stop_token TEXT;
CREATE UNIQUE INDEX IF NOT EXISTS parent_reporters_stop_token_key ON parent_reporters (stop_token)
    WHERE stop_token IS NOT NULL;

-- When the parent was last told what a person found, so a second run of the same outcome
-- doesn't write to them twice.
ALTER TABLE parent_checks ADD COLUMN IF NOT EXISTS told_at TIMESTAMPTZ;
ALTER TABLE parent_checks ADD COLUMN IF NOT EXISTS told_status TEXT;
