-- A batch of camp emails goes out only with a one-time code emailed to Andrew
-- (campfinder/owners/approval.py, docs/owner-confirmation.md). One row per batch asked for:
-- which camps, a digest of the exact emails he was shown, and a keyed hash of the code, never
-- the code. Not family data.
CREATE TABLE IF NOT EXISTS outreach_approvals (
    id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    kind         TEXT NOT NULL CHECK (kind IN ('listing', 'season_update')),
    camp_ids     JSONB NOT NULL,
    emails_hash  TEXT NOT NULL,
    code_hash    TEXT NOT NULL,
    requested_by TEXT NOT NULL,
    tries        INTEGER NOT NULL DEFAULT 0,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    expires_at   TIMESTAMPTZ NOT NULL,
    used_at      TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS outreach_approvals_created_idx ON outreach_approvals (created_at DESC);
ALTER TABLE outreach_approvals ENABLE ROW LEVEL SECURITY;
