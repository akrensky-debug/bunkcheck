-- Listing links that answered 404 on the Monday re-read, replaced with the page each camp's own site
-- links now. Six links at five camps, each checked on 31 December 2026 by a Claude session, approved
-- by Andrew by merging this. It emails no one. Safe to rerun: a link changes only while the listing
-- still has the old address. Skips a camp whose owner has already confirmed the listing.
-- Not here (no working page to point to yet): Rocky Hill, Holly Hill Farm, Shore's iSTEAM Robotics
-- and CMCB's SummerARTS & Music.

DROP TABLE IF EXISTS pg_temp.link_fix;
CREATE TEMP TABLE link_fix (camp_id uuid, field text, old_url text, new_url text, evidence text) ON COMMIT DROP;
INSERT INTO link_fix VALUES
        ('f9e366c6-3668-5905-8109-d8a23a8182b1'::uuid, 'website_url', 'https://www.arnoldsgymnastics.com/camps', 'https://www.arnoldsgymnastics.com/events-camps', 'Old page answers 404. The site''s Summer Camps menu item links here; the page has the Summer Camp Program section.'),
        ('f9e366c6-3668-5905-8109-d8a23a8182b1'::uuid, 'registration_url', 'https://www.arnoldsgymnastics.com/portal/summer-camp', 'https://www.arnoldsgymnastics.com/portal389e/booking', 'Old page answers 404. The camps page''s "Enroll Now! Mansfield Only" button links here (Mansfield Portal).'),
        ('2f8bd983-86a3-54d5-853d-478c9b609084'::uuid, 'website_url', 'https://saunderstownyachtclub.org/home-public/junior-sailing-public/', 'https://saunderstownyachtclub.org/junior-sailing', 'Old page answers 404. The club''s Sailing menu links Junior Sailing here.'),
        ('db1d9b2c-25d7-517b-9da7-cfddc6fb9abf'::uuid, 'website_url', 'https://www.metrowestymca.org/camp/camp-clearbrook', 'https://www.metrowestymca.org/camps/camp-clearbrook', 'Old page answers 404. The Summer Day Camp page links Camp Clearbrook here; it shows the 2027 season (June 21 to August 27).'),
        ('4ad889a7-bf34-56ce-ae80-9540192c5edc'::uuid, 'website_url', 'https://www.metrowestymca.org/camp/camp-ocp', 'https://www.metrowestymca.org/camps/ocp-summer-program', 'Old page answers 404. The Summer Day Camp page links the OCP Summer Program here; it shows the 2027 season (June 21 to August 20).'),
        ('d8649946-4161-5c38-a2f2-c60b91d878de'::uuid, 'website_url', 'https://danforth.framingham.edu/learn-create/children-summer-arts/', 'https://danforth.framingham.edu/summer-arts/', 'Old page answers 404. The art school menu links Summer Arts here; the page links the Summer Arts 2027 catalog.');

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
SELECT camp_id, field, 'public_web', new_url, DATE '2026-12-31', 'The listed page answered 404; the camp''s own site links this page instead. Checked by Claude on 2026-12-31, approved by Andrew Krensky'
FROM link_fix
ON CONFLICT (camp_id, field_name) DO UPDATE SET source_type = EXCLUDED.source_type,
  source_url = EXCLUDED.source_url, last_verified = EXCLUDED.last_verified, notes = EXCLUDED.notes;
