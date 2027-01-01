-- Holly Hill Farm's registration link, after migration 0073 fixed six others. The old registration site
-- didn't connect on 31 December 2026; the farm now takes registrations on its own MyRec site. Checked by
-- a Claude session, approved by Andrew by merging this. It emails no one. Safe to rerun: the link changes
-- only while the listing still has the old address. Skips the camp if its owner confirmed the listing.
-- First merged as 0076, the same number as 0076_day_sessions.sql, and applied under that name on
-- 1 January 2027. Renamed to 0077 so the numbers stay unique. Running it again changes nothing:
-- the listing no longer has the old link.

DROP TABLE IF EXISTS pg_temp.link_fix;
CREATE TEMP TABLE link_fix (camp_id uuid, field text, old_url text, new_url text, evidence text) ON COMMIT DROP;
INSERT INTO link_fix VALUES
        ('1276cf19-c6f1-5664-8d1e-58f132f6b101'::uuid, 'registration_url', 'https://hollyhillfarmprogramregistration.org', 'https://hollyhillfarmma.myrec.com/info/activities/default.aspx', 'Old registration site did not connect on 31 December 2026. The MyRec site is the farm''s own: it gives the farm''s address, programs@hollyhillfarm.org and its phone number, and lists Camps.');

-- Only links the listing still has, at camps the owner hasn't confirmed.
DELETE FROM link_fix f USING camps c
WHERE c.id = f.camp_id
  AND (c.verification_status = 'camp_verified'
       OR (f.field = 'website_url' AND c.website_url IS DISTINCT FROM f.old_url)
       OR (f.field = 'registration_url' AND c.registration_url IS DISTINCT FROM f.old_url));
DELETE FROM link_fix f WHERE NOT EXISTS (SELECT 1 FROM camps c WHERE c.id = f.camp_id);

INSERT INTO listing_changes (camp_id, changed_by, actor, field_name, old_value, new_value, raw_message)
SELECT camp_id, 'team', 'Claude check, approved by Andrew', field, to_jsonb(old_url), to_jsonb(new_url), evidence
FROM link_fix;

UPDATE camps c SET website_url = f.new_url, updated_at = now()
FROM link_fix f WHERE f.camp_id = c.id AND f.field = 'website_url';

UPDATE camps c SET registration_url = f.new_url, updated_at = now()
FROM link_fix f WHERE f.camp_id = c.id AND f.field = 'registration_url';

UPDATE camps c SET sources = array_append(c.sources, f.new_url)
FROM link_fix f WHERE f.camp_id = c.id AND NOT (f.new_url = ANY(coalesce(c.sources, '{}'::text[])));

INSERT INTO field_sources (camp_id, field_name, source_type, source_url, last_verified, notes)
SELECT camp_id, field, 'public_web', new_url, DATE '2026-12-31', 'The old registration site did not connect; this is the farm''s own registration site. Checked by Claude on 2026-12-31, approved by Andrew Krensky'
FROM link_fix
ON CONFLICT (camp_id, field_name) DO UPDATE SET source_type = EXCLUDED.source_type,
  source_url = EXCLUDED.source_url, last_verified = EXCLUDED.last_verified, notes = EXCLUDED.notes;
