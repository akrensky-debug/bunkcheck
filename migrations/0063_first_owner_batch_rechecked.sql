-- The first nine owner emails, re-read on 30 December 2026 against each camp's own pages before
-- sending (docs/owner-confirmation.md). Dates, ages and prices still match, with two changes.
-- Checked by a Claude session, approved by Andrew by merging this. Safe to rerun: every
-- statement checks before it writes, and an owner's answer since then is never overwritten.

-- Change 1. Camp JORI, campjori.com/dates-and-rates: "2 Week - Mini 2 *Now open to both new &
-- returning campers ... New Camper: $4,148 Returning Camper: $4,648". We had only the first price.
WITH added AS (
    INSERT INTO sessions (id, camp_id, name, start_date, end_date, price, availability)
    SELECT '057fcd62-b170-5a4a-93d8-67f90b2a5d52'::uuid, camp_id, '2 Week - Mini 2 (returning campers)', start_date, end_date, 4648, 'unknown'
    FROM sessions WHERE id = '48835d4b-2c1d-5701-ac66-c245df822525'
    ON CONFLICT DO NOTHING
    RETURNING id, camp_id
)
INSERT INTO listing_changes (camp_id, session_id, changed_by, actor, field_name, old_value, new_value, raw_message)
SELECT camp_id, id, 'team', 'Claude check, approved by Andrew', 'session_added', NULL, to_jsonb(4648),
       'Site: "New Camper: $4,148 Returning Camper: $4,648"' FROM added;

-- Change 2. Three camps are taking 2027 sign-ups now: Camp JORI ("Enroll for Summer 2027"), Cast No
-- Shadows ("Book full week" on every summer camp) and MACH 1 ("REGISTRATION OPEN" on every week).
WITH opened AS (
    UPDATE sessions SET availability = 'open', updated_at = now()
    WHERE camp_id IN ('9a26e52e-5426-59fa-a813-03dbbc529a5c',   -- Camp JORI
                      '619d4bf7-0dc8-51e0-a609-9cd70a77f04e',   -- Cast No Shadows Stables
                      'd4983cff-561f-5cf2-b391-1147a15c2af2')   -- MACH 1 Soccer Camps
      AND start_date BETWEEN '2027-06-01' AND '2027-08-31' AND availability = 'unknown'
      AND EXISTS (SELECT 1 FROM camps c WHERE c.id = camp_id AND c.verification_status <> 'camp_verified')
    RETURNING id, camp_id
)
INSERT INTO listing_changes (camp_id, session_id, changed_by, actor, field_name, old_value, new_value, raw_message)
SELECT camp_id, id, 'team', 'Claude check, approved by Andrew', 'availability', to_jsonb('unknown'::text),
       to_jsonb('open'::text), 'Registration for 2027 is open on the camp''s site, read 2026-12-30' FROM opened;

-- The day we last checked all nine.
UPDATE camps SET last_reviewed_date = '2026-12-30T12:00:00-05:00'
WHERE verification_status = 'team_verified' AND last_reviewed_date < '2026-12-30T12:00:00-05:00' AND id IN (
    'dbad0945-079d-5ff2-b228-137cc644a6ac', '9a26e52e-5426-59fa-a813-03dbbc529a5c', '619d4bf7-0dc8-51e0-a609-9cd70a77f04e',
    '06996049-9064-5f18-9ec9-d012aac03ced', 'd4983cff-561f-5cf2-b391-1147a15c2af2', '7073dccd-f7b1-5869-9db9-1edd052645dc',
    '07e6c4da-dbf2-5b97-9c90-3e1cdd4fab8a', 'cb1b6d2d-672c-5430-895a-183db266bde3', 'c449c0bc-c7ef-5ac1-87a2-9344beb7167a');
