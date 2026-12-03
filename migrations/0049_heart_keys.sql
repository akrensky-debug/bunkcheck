-- Hearts: a parent hearts a camp to hear when its registration date is posted, when it opens
-- soon, and when it opens. A heart is a confirmed registration_alerts row. The first heart
-- sends the usual confirm email; confirming it gives that browser a key, so later hearts on the
-- same device need no new email. Only the key's SHA-256 is kept. No name, child or family.
-- Only the backend (service key) reads this table.

CREATE TABLE IF NOT EXISTS heart_keys (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email         TEXT NOT NULL,                  -- the confirmed address, lowercased
    key_hash      TEXT NOT NULL UNIQUE,           -- sha256 of the key the browser holds
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    last_used_at  TIMESTAMPTZ,
    revoked_at    TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS heart_keys_email_idx ON heart_keys (email);

ALTER TABLE heart_keys ENABLE ROW LEVEL SECURITY;
