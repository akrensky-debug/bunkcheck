-- The first batch of listing emails (docs/owner-confirmation.md): nine Rhode Island camps checked
-- against their own websites on 30 November 2026, with three fixes the check found. Sending needs
-- a check first; this records it the way `python -m campfinder.owners checked` does (status
-- team_verified, last_reviewed_date, and a line in listing_changes). Checked by a Claude session,
-- approved by Andrew by merging this. Summer at St. Andrew's is held: its schedule has no year on
-- the page and its prices aren't there. Safe to rerun: every statement checks before it writes.

-- Fix 1. Camp JORI: the overnight program is for children entering grades 3 to 8 (campjori.com/dates-and-rates).
INSERT INTO listing_changes (camp_id, changed_by, actor, field_name, old_value, new_value, raw_message)
SELECT id, 'team', 'Claude check, approved by Andrew', 'grade_min', to_jsonb(grade_min), to_jsonb(3),
       'Site: "Darom (entering grades 3-6) and Tzafon (entering grades 7 and 8)"'
FROM camps WHERE id = '9a26e52e-5426-59fa-a813-03dbbc529a5c' AND grade_min IS DISTINCT FROM 3;
UPDATE camps SET grade_min = 3 WHERE id = '9a26e52e-5426-59fa-a813-03dbbc529a5c' AND grade_min IS DISTINCT FROM 3;

-- Fix 2. MACH 1 Soccer: ages from its age groups (U6 to U14), and the full-day price on each
-- North Smithfield week (mach1fc.com/camps: "$279/full week camp, $179/half day camp").
INSERT INTO listing_changes (camp_id, changed_by, actor, field_name, old_value, new_value, raw_message)
SELECT id, 'team', 'Claude check, approved by Andrew', 'ages', jsonb_build_object('min', age_min, 'max', age_max),
       jsonb_build_object('min', 5, 'max', 14), 'Site age groups: U6-U8, U7-U11, U12-U14'
FROM camps WHERE id = 'd4983cff-561f-5cf2-b391-1147a15c2af2' AND (age_min IS NULL OR age_max IS NULL);
UPDATE camps SET age_min = 5, age_max = 14
WHERE id = 'd4983cff-561f-5cf2-b391-1147a15c2af2' AND (age_min IS NULL OR age_max IS NULL);

INSERT INTO listing_changes (camp_id, session_id, changed_by, actor, field_name, old_value, new_value, raw_message)
SELECT camp_id, id, 'team', 'Claude check, approved by Andrew', 'price', 'null'::jsonb, to_jsonb(279),
       'Site: "$279/full week camp, $179/half day camp"'
FROM sessions WHERE camp_id = 'd4983cff-561f-5cf2-b391-1147a15c2af2' AND price IS NULL;
UPDATE sessions SET price = 279 WHERE camp_id = 'd4983cff-561f-5cf2-b391-1147a15c2af2' AND price IS NULL;

-- Fix 3. Arts Alive!: "2027 Summer Camp Registration Opens March 1, 2027" (artsaliveri.org).
INSERT INTO registration_windows (camp_id, session_id, opens_at, source_url, verified, notes, updated_at)
SELECT 'dbad0945-079d-5ff2-b228-137cc644a6ac'::uuid, NULL, '2027-03-01T00:00:00-05:00'::timestamptz,
       'https://artsaliveri.org/summer-camp-performing-arts/', FALSE,
       'From the camp''s site, checked 2026-11-30: "2027 Summer Camp Registration Opens March 1, 2027"; day only, no time given', now()
WHERE EXISTS (SELECT 1 FROM camps WHERE id = 'dbad0945-079d-5ff2-b228-137cc644a6ac')
  AND NOT EXISTS (SELECT 1 FROM registration_windows w WHERE w.camp_id = 'dbad0945-079d-5ff2-b228-137cc644a6ac'
                  AND w.opens_at >= '2026-09-01');

-- The check itself: nine camps whose listings match their sites (after the fixes above).
WITH checked(id) AS (VALUES
    ('dbad0945-079d-5ff2-b228-137cc644a6ac'::uuid),  -- Arts Alive! Summer Camp
    ('9a26e52e-5426-59fa-a813-03dbbc529a5c'::uuid),  -- Camp JORI
    ('619d4bf7-0dc8-51e0-a609-9cd70a77f04e'::uuid),  -- Cast No Shadows Stables
    ('06996049-9064-5f18-9ec9-d012aac03ced'::uuid),  -- Fore Court Summer Tennis Camp
    ('d4983cff-561f-5cf2-b391-1147a15c2af2'::uuid),  -- MACH 1 Soccer Camps
    ('7073dccd-f7b1-5869-9db9-1edd052645dc'::uuid),  -- RWU Marine Biology Camp
    ('07e6c4da-dbf2-5b97-9c90-3e1cdd4fab8a'::uuid),  -- Next Stop BROADWAY at PPAC
    ('cb1b6d2d-672c-5430-895a-183db266bde3'::uuid),  -- Sail Newport
    ('c449c0bc-c7ef-5ac1-87a2-9344beb7167a'::uuid)   -- YMCA Camp Fuller
), logged AS (
    INSERT INTO listing_changes (camp_id, changed_by, actor, field_name, old_value, new_value)
    SELECT c.id, 'team', 'Claude check, approved by Andrew', 'verification_status',
           to_jsonb('unverified'::text), to_jsonb('team_verified'::text)
    FROM camps c JOIN checked USING (id) WHERE c.verification_status = 'unverified'
    RETURNING camp_id
)
UPDATE camps SET verification_status = 'team_verified', last_reviewed_date = now()
WHERE id IN (SELECT camp_id FROM logged);
