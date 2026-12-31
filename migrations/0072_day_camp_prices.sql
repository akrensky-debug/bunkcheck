-- Day prices two camps post and we didn't list. Read on each camp's own site on 31 December 2026 by a
-- Claude session, approved by Andrew by merging this. It emails no one. Safe to rerun. Skips a camp
-- whose owner has already confirmed the listing.

-- 1. Camp Hochelaga day camp: $615 a week, its full rate (Tier A). Lower tiers are scholarship rates.
WITH day(id) AS (VALUES
    ('5c14a0dc-fdcf-5e49-a6a3-60f7d854c664'::uuid),
    ('06af2896-c39c-5e6e-bf93-7e73175ea98a'::uuid),
    ('58305976-6336-559a-81c7-657484d4f3fd'::uuid),
    ('78aacca0-aaa0-5de5-9812-376114790534'::uuid),
    ('277e19e1-235e-52de-984d-8e6e7c351785'::uuid),
    ('0dced1d3-8ed7-5375-9bcd-e50938656c98'::uuid),
    ('4f596bd7-e401-5aea-8719-b25ec6344189'::uuid),
    ('58d32865-41c2-5a96-8b95-bcbc0caaba1f'::uuid),
    ('f8624dfa-262e-5574-abeb-c2bcad278e85'::uuid)
), done AS (
    UPDATE sessions s SET price = 615 FROM day, camps c
    WHERE s.id = day.id AND c.id = s.camp_id AND s.price IS NULL AND c.verification_status <> 'camp_verified'
    RETURNING s.camp_id
), logged AS (
    INSERT INTO listing_changes (camp_id, changed_by, actor, field_name, old_value, new_value, raw_message)
    SELECT DISTINCT camp_id, 'team', 'Claude check, approved by Andrew', 'sessions', 'null'::jsonb, '"Day camp sessions: $615"'::jsonb,
           'Day camp rate on the camp''s own site, read 2026-12-31' FROM done
    RETURNING camp_id
)
UPDATE camps SET updated_at = now() WHERE id IN (SELECT camp_id FROM logged);

-- 2. Dean Summer Arts Institute: the live listing still had 2026's dates, and only the residential price.
-- 2027 runs July 25 to August 1, $1,800 residential and $1,500 commuter.
INSERT INTO listing_changes (camp_id, changed_by, actor, field_name, old_value, new_value, raw_message)
SELECT id, 'team', 'Claude check, approved by Andrew', 'sessions', to_jsonb(season_year), '"2027: residential $1,800, commuter $1,500"'::jsonb,
       '2027 dates and rates on the camp''s own site, read 2026-12-31'
FROM camps WHERE id = '201d853e-d745-5157-9549-8f74725beecb' AND season_year < 2027 AND verification_status <> 'camp_verified';

DELETE FROM sessions s USING camps c
WHERE c.id = s.camp_id AND c.id = '201d853e-d745-5157-9549-8f74725beecb' AND s.start_date < '2027-01-01' AND c.verification_status <> 'camp_verified';

INSERT INTO sessions (id, camp_id, name, start_date, end_date, length_days, length_weeks, price, full_season, availability)
SELECT v.id, c.id, v.name, '2027-07-25', '2027-08-01', 8, 1.1, v.price, FALSE, 'unknown'
FROM camps c, (VALUES
    ('0131c761-738f-5629-8fd1-9db68d2f72c3'::uuid, 'Dance Intensive (residential)', 1800),
    ('79955c0a-2eed-565d-9d43-605c119f5d8c'::uuid, 'Dance Intensive (commuter)', 1500),
    ('e9126e0f-c0b6-5ee4-bbce-ea39273d5653'::uuid, 'Musical Theatre Intensive (residential)', 1800),
    ('0efedd72-9d3f-5504-950e-94a74554e284'::uuid, 'Musical Theatre Intensive (commuter)', 1500)
) AS v(id, name, price)
WHERE c.id = '201d853e-d745-5157-9549-8f74725beecb' AND c.season_year < 2027 AND c.verification_status <> 'camp_verified'
ON CONFLICT (id) DO NOTHING;

UPDATE camps SET season_year = 2027, last_updated_date = '2026-12-31', updated_at = now()
WHERE id = '201d853e-d745-5157-9549-8f74725beecb' AND season_year < 2027 AND verification_status <> 'camp_verified';
