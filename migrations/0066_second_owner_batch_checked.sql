-- The second batch of listing emails (docs/owner-confirmation.md): ten Rhode Island camps checked
-- against their own websites on 31 December 2026, with the fixes the check found. Same shape as
-- 0054: status team_verified, last_reviewed_date, and a line in listing_changes for each change.
-- Checked by a Claude session, approved by Andrew by merging this. It emails no one.
-- Safe to rerun: every statement checks before it writes.

-- Fix 1. Summer at St. Andrew's (summeratsaintandrews.org/programs), under "2027 CAMP THEME WEEKs":
-- "Cost: $415.00/week 9:00am-3:00pm *$330.00/week of July 4". We had last summer's $385 and $305.
WITH moved AS (
    UPDATE sessions s SET price = v.new, updated_at = now()
    FROM (VALUES (385, 415), (305, 330)) AS v(old, new)
    WHERE s.camp_id = 'a2cc1e51-bb8f-5db5-987b-9fab2a072d67' AND s.start_date BETWEEN '2027-06-01' AND '2027-08-31' AND s.price = v.old
    RETURNING s.id, s.camp_id, v.old, v.new
)
INSERT INTO listing_changes (camp_id, session_id, changed_by, actor, field_name, old_value, new_value, raw_message)
SELECT camp_id, id, 'team', 'Claude check, approved by Andrew', 'price', to_jsonb(old), to_jsonb(new),
       'Site: "Cost: $415.00/week 9:00am-3:00pm *$330.00/week of July 4"' FROM moved;
INSERT INTO listing_changes (camp_id, changed_by, actor, field_name, old_value, new_value, raw_message)
SELECT id, 'team', 'Claude check, approved by Andrew', 'price_per_week', to_jsonb(price_per_week), to_jsonb(415),
       'Site: Voyager $415; weekly camps from $215 (Rovers, short week) to $495 (arts)'
FROM camps WHERE id = 'a2cc1e51-bb8f-5db5-987b-9fab2a072d67' AND price_per_week = 385;
UPDATE camps SET price_per_week = 415, price_min = 215, price_max = 495
WHERE id = 'a2cc1e51-bb8f-5db5-987b-9fab2a072d67' AND price_per_week = 385;

-- Fix 2. URI Summer Music Academy: commuters pay less and we only listed the residential prices.
WITH added AS (
    INSERT INTO sessions (id, camp_id, name, start_date, end_date, price, availability)
    SELECT v.id, c.id, v.name, v.starts, v.ends, v.price, 'unknown'
    FROM camps c, (VALUES
        ('208fa4eb-85b7-595d-9027-cdaf6e7909f8'::uuid, 'Week 1 (commuter)', '2027-07-18'::date, '2027-07-24'::date, 1050),
        ('fd9bca0e-e27d-5eff-a6fa-ea4806ec318e'::uuid, 'Week 2 (commuter)', '2027-07-25'::date, '2027-08-01'::date, 1200),
        ('d0d784c2-6dd2-509f-a4cc-111a944a5a5d'::uuid, 'Both weeks (commuter)', '2027-07-18'::date, '2027-08-01'::date, 2250)
    ) AS v(id, name, starts, ends, price)
    WHERE c.id = 'a98d064b-11c4-5d89-81fc-f8b1e4a82feb'
    ON CONFLICT DO NOTHING
    RETURNING id, camp_id, price
)
INSERT INTO listing_changes (camp_id, session_id, changed_by, actor, field_name, old_value, new_value, raw_message)
SELECT camp_id, id, 'team', 'Claude check, approved by Andrew', 'session_added', NULL, to_jsonb(price),
       'Site: "Commuter both weeks: $2,250 Commuter week 1: $1050 Commuter week 2: $1200"' FROM added;

-- Fix 3. Registration dates four camps have posted and we didn't have.
INSERT INTO registration_windows (camp_id, session_id, opens_at, source_url, verified, notes, updated_at)
SELECT c.id, NULL, '2027-01-13T17:30:00-05:00'::timestamptz, 'https://newportartmuseum.org/classes/summer-camp-at-newport-art-museum/', TRUE,
       'From the camp''s site, checked 2026-12-31: "Registration for Summer Camp 2027 opens Wednesday, January 13 at 5:30 PM."; Read on the camp''s own page by a Claude session on 2026-12-31, not by a person; approved by Andrew by merging this; verified by Bunkcheck on 2026-12-31', now()
FROM camps c WHERE c.id = 'de70d8d9-c742-5aec-991b-f1d873e661e8' AND NOT EXISTS (
    SELECT 1 FROM registration_windows w WHERE w.camp_id = c.id AND w.session_id IS NULL AND w.opens_at >= '2026-07-01');

INSERT INTO registration_windows (camp_id, session_id, opens_at, source_url, verified, notes, updated_at)
SELECT c.id, NULL, '2027-01-27T00:00:00-05:00'::timestamptz, 'https://precollege.brown.edu/apply', TRUE,
       'From the camp''s site, checked 2026-12-31: "Summer 2027 Application Dates and Deadlines: Application Opens Wednesday, January 27, 2027"; day only, no time given; Read on the camp''s own page by a Claude session on 2026-12-31, not by a person; approved by Andrew by merging this; verified by Bunkcheck on 2026-12-31', now()
FROM camps c WHERE c.id = 'defd3bd4-cfc7-5818-8170-a2b5749d896a' AND NOT EXISTS (
    SELECT 1 FROM registration_windows w WHERE w.camp_id = c.id AND w.session_id IS NULL AND w.opens_at >= '2026-07-01');

INSERT INTO registration_windows (camp_id, session_id, opens_at, source_url, verified, notes, updated_at)
SELECT c.id, NULL, '2027-02-01T09:00:00-05:00'::timestamptz, 'https://summeratsaintandrews.org/', TRUE,
       'From the camp''s site, checked 2026-12-31: "Registration opens on February 1. ... 01 FEB Registration Opens at 9:00am"; the year isn''t printed: the same calendar gives 5 July as a Monday and 2027 theme weeks; Read on the camp''s own page by a Claude session on 2026-12-31, not by a person; approved by Andrew by merging this; verified by Bunkcheck on 2026-12-31', now()
FROM camps c WHERE c.id = 'a2cc1e51-bb8f-5db5-987b-9fab2a072d67' AND NOT EXISTS (
    SELECT 1 FROM registration_windows w WHERE w.camp_id = c.id AND w.session_id IS NULL AND w.opens_at >= '2026-07-01');

INSERT INTO registration_windows (camp_id, session_id, opens_at, source_url, verified, notes, updated_at)
SELECT c.id, NULL, '2026-11-04T00:00:00-05:00'::timestamptz, 'https://precollege.risd.edu/on-campus/application-information', TRUE,
       'From the camp''s site, checked 2026-12-31: "Now accepting applications for summer 2027! ... NOV 4, 2026 Applications open"; day only, no time given; Read on the camp''s own page by a Claude session on 2026-12-31, not by a person; approved by Andrew by merging this; verified by Bunkcheck on 2026-12-31', now()
FROM camps c WHERE c.id = '271b37e6-d844-5ff9-8e67-8543151f9f6e' AND NOT EXISTS (
    SELECT 1 FROM registration_windows w WHERE w.camp_id = c.id AND w.session_id IS NULL AND w.opens_at >= '2026-07-01');

-- Fix 4. Three camps are taking 2027 sign-ups now: RWU Forensic Science and RWU Architecture (their
-- 2027 forms are live) and URI ("Register for URI SMA 2027 until June 18, 2027!").
WITH opened AS (
    UPDATE sessions SET availability = 'open', updated_at = now()
    WHERE camp_id IN ('6d9e13c5-7fb2-507b-ad82-9cd16e2c208b',   -- RWU Forensic Science
                      '9db10c45-f5fb-58cf-826c-ca3adb5a34b2',   -- RWU Architecture
                      'a98d064b-11c4-5d89-81fc-f8b1e4a82feb')   -- URI Summer Music Academy
      AND start_date BETWEEN '2027-06-01' AND '2027-08-31' AND availability = 'unknown'
      AND EXISTS (SELECT 1 FROM camps c WHERE c.id = camp_id AND c.verification_status <> 'camp_verified')
    RETURNING id, camp_id
)
INSERT INTO listing_changes (camp_id, session_id, changed_by, actor, field_name, old_value, new_value, raw_message)
SELECT camp_id, id, 'team', 'Claude check, approved by Andrew', 'availability', to_jsonb('unknown'::text),
       to_jsonb('open'::text), 'Registration for 2027 is open on the camp''s site, read 2026-12-31' FROM opened;

-- The check itself: ten camps whose listings match their sites (after the fixes above).
WITH checked(id) AS (VALUES
    ('7dca1335-c82b-5714-879d-1b84361acbdc'::uuid),  -- Theater Camp in Lincoln Woods
    ('d74b1d5f-13a4-5b1d-9ceb-1d671ee861c7'::uuid),  -- Courage Quest
    ('1e8b82a1-ad24-5cae-a06b-1141a8453278'::uuid),  -- Newport Jazz Summer Camp
    ('a98d064b-11c4-5d89-81fc-f8b1e4a82feb'::uuid),  -- URI Summer Music Academy
    ('6d9e13c5-7fb2-507b-ad82-9cd16e2c208b'::uuid),  -- RWU Forensic Science
    ('9db10c45-f5fb-58cf-826c-ca3adb5a34b2'::uuid),  -- RWU Architecture
    ('de70d8d9-c742-5aec-991b-f1d873e661e8'::uuid),  -- Newport Art Museum
    ('defd3bd4-cfc7-5818-8170-a2b5749d896a'::uuid),  -- Brown Pre-College
    ('271b37e6-d844-5ff9-8e67-8543151f9f6e'::uuid),  -- RISD Pre-College
    ('a2cc1e51-bb8f-5db5-987b-9fab2a072d67'::uuid)   -- Summer at St. Andrew's
), logged AS (
    INSERT INTO listing_changes (camp_id, changed_by, actor, field_name, old_value, new_value)
    SELECT c.id, 'team', 'Claude check, approved by Andrew', 'verification_status',
           to_jsonb('unverified'::text), to_jsonb('team_verified'::text)
    FROM camps c JOIN checked USING (id) WHERE c.verification_status = 'unverified'
    RETURNING camp_id
)
UPDATE camps SET verification_status = 'team_verified', last_reviewed_date = now()
WHERE id IN (SELECT camp_id FROM logged);
