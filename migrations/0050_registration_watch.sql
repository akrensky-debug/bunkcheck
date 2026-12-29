-- The Monday and Tuesday re-read (campfinder/watch): each camp's own pages, read for the date
-- registration opens. What a page said last time, and the dates found for a person to check.
-- Only the backend (service key) reads these tables. No family data.

CREATE TABLE IF NOT EXISTS registration_watch_pages (
    id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    camp_id          UUID NOT NULL REFERENCES camps(id) ON DELETE CASCADE,
    url              TEXT NOT NULL,
    last_checked_at  TIMESTAMPTZ,
    last_status      TEXT,          -- read, unchanged, refused, failed
    content_hash     TEXT,          -- sha256 of the page text, so an unchanged page isn't read again
    last_error       TEXT,
    UNIQUE (camp_id, url)
);

CREATE TABLE IF NOT EXISTS registration_findings (
    id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    camp_id            UUID NOT NULL REFERENCES camps(id) ON DELETE CASCADE,
    url                TEXT NOT NULL,
    season_year        INT NOT NULL,
    opens_on           DATE NOT NULL,
    opens_time         TEXT,          -- "09:00", local; null when the page gives a day only
    opens_for          TEXT,          -- "new families", "lottery entries"; null for everyone
    quote              TEXT NOT NULL, -- the page's own words, checked to appear on it
    note               TEXT,
    found_at           TIMESTAMPTZ NOT NULL DEFAULT now(),
    status             TEXT NOT NULL DEFAULT 'new' CHECK (status IN ('new', 'emailed', 'applied', 'rejected')),
    review_token_hash  TEXT UNIQUE,
    handled_by         TEXT,
    handled_at         TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS registration_findings_camp_idx ON registration_findings (camp_id, found_at);

ALTER TABLE registration_watch_pages ENABLE ROW LEVEL SECURITY;
ALTER TABLE registration_findings    ENABLE ROW LEVEL SECURITY;
