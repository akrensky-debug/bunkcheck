-- A link to a family's summer plan, for friends (docs/summer-board.md, "Share with friends").
-- One live link per family: making a new one withdraws the old. Only the SHA-256 of the token is
-- kept. Only the backend (service key) touches this table.

CREATE TABLE IF NOT EXISTS plan_shares (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    family_id       UUID NOT NULL REFERENCES families(id) ON DELETE CASCADE,
    show_names      BOOLEAN NOT NULL DEFAULT FALSE,   -- kids' first names; off unless the parent says so
    token_hash      TEXT NOT NULL UNIQUE,
    expires_at      TIMESTAMPTZ NOT NULL,
    revoked_at      TIMESTAMPTZ,
    open_count      INTEGER NOT NULL DEFAULT 0,
    last_opened_at  TIMESTAMPTZ,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS plan_shares_family_idx ON plan_shares (family_id, created_at);

ALTER TABLE plan_shares ENABLE ROW LEVEL SECURITY;
