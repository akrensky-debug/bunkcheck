-- Camps that take day and overnight campers show up in both searches. The camp's main type stays;
-- a second flag says what else it offers. Each was read on the camp's own site on 31 December 2026 by
-- a Claude session, approved by Andrew by merging this. It emails no one. Safe to rerun. Skips a camp
-- whose owner has already confirmed the listing.

-- 1. Overnight, but typed specialty. Acadia: "The tuition includes room and board". Smirkus: every
-- program but a one day taster. Deer Lake: "Wednesday through Friday are overnight on the trail".
WITH overnight(id) AS (VALUES
    ('06221faa-3310-5484-aaf8-d9003b41e035'::uuid),  -- acadia-institute-of-oceanography-mount-desert
    ('40ff42d2-f8ec-5a05-b4d4-5e8c0cb740f0'::uuid),  -- smirkus-camp-greensboro
    ('5f075ec6-5927-5565-97eb-8a21e44ee97b'::uuid)   -- deer-lake-wilderness-school-killingworth
), logged AS (
    INSERT INTO listing_changes (camp_id, changed_by, actor, field_name, old_value, new_value, raw_message)
    SELECT c.id, 'team', 'Claude check, approved by Andrew', 'camp_type', to_jsonb(c.camp_type), to_jsonb('sleepaway'::text),
           'Overnight on the camp''s own site, read 2026-12-31'
    FROM camps c JOIN overnight USING (id) WHERE c.camp_type <> 'sleepaway' AND c.verification_status <> 'camp_verified'
    RETURNING camp_id
)
UPDATE camps SET camp_type = 'sleepaway', is_sleepaway = TRUE, is_day_camp = FALSE, is_specialty = FALSE, updated_at = now()
WHERE id IN (SELECT camp_id FROM logged);

-- 2. Day or specialty camps where kids can also stay overnight.
WITH also(id) AS (VALUES
    ('1e8b82a1-ad24-5cae-a06b-1141a8453278'::uuid),  -- newport-jazz-summer-camp-newport
    ('271b37e6-d844-5ff9-8e67-8543151f9f6e'::uuid),  -- risd-pre-college-providence
    ('c42745df-dc9a-5d7e-9034-1a65d95ae207'::uuid),  -- pll-rhode-island-overnight-lacrosse-camp-2026-bristol
    ('6e94f7c6-578d-5f92-ad24-554fd4eee584'::uuid),  -- revolution-girls-volleyball-camp-salve-regina-newport
    ('e960a7aa-d5e0-5266-9599-f6dbcb8014c9'::uuid),  -- ballet-ri-summer-dance-intensive-providence
    ('70390d15-fb9f-55b7-bb69-c2988e14fc94'::uuid),  -- nike-boys-basketball-camp-sacred-heart-university-fairfield
    ('44786fef-9600-56b8-9fc4-098c73f56d44'::uuid),  -- nike-field-hockey-camp-sacred-heart-university-fairfield
    ('ecb5437f-6b76-5390-9306-a573ae011e3e'::uuid),  -- nike-football-skills-camp-sacred-heart-university-fairfield
    ('b31aad7e-e7fd-56bc-8674-bd21dd0f8dfa'::uuid),  -- sacred-heart-university-boys-lacrosse-camp-fairfield
    ('d7d18672-fdf2-5c4b-91c1-7243e9bf0584'::uuid),  -- summer-youth-academy-series-west-haven
    ('201d853e-d745-5157-9549-8f74725beecb'::uuid),  -- dean-summer-arts-institute
    ('9e8849a5-1180-56c9-8b2e-4e571223b766'::uuid),  -- id-tech-at-mit-cambridge
    ('2e585c09-3449-521f-8341-bcdc43a0d16e'::uuid),  -- bill-pilats-the-goalie-school-for-boys-newburgh
    ('21d3f21c-3edc-5b02-998d-653446793ad5'::uuid)   -- camp-shelly-ridge-lafayette-hill
), logged AS (
    INSERT INTO listing_changes (camp_id, changed_by, actor, field_name, old_value, new_value, raw_message)
    SELECT c.id, 'team', 'Claude check, approved by Andrew', 'is_sleepaway', to_jsonb(FALSE), to_jsonb(TRUE),
           'Takes day and overnight campers, on the camp''s own site, read 2026-12-31'
    FROM camps c JOIN also USING (id) WHERE c.is_sleepaway IS NOT TRUE AND c.verification_status <> 'camp_verified'
    RETURNING camp_id
)
UPDATE camps SET is_sleepaway = TRUE, updated_at = now() WHERE id IN (SELECT camp_id FROM logged);

-- 3. Sleepaway camps that list day camp or commuter sessions.
WITH also(id) AS (VALUES
    ('a98d064b-11c4-5d89-81fc-f8b1e4a82feb'::uuid),  -- uri-summer-music-academy-kingston
    ('5390b301-a793-54a2-8295-0167bc9057bb'::uuid),  -- camp-laurelwood-madison
    ('7073d63a-85f4-5fa6-ad6e-6fe83fb893c0'::uuid),  -- ymca-camp-mohawk-litchfield
    ('f7284eb1-b4dd-5d57-8e1a-12061b0bfcab'::uuid),  -- camp-hochelaga-south-hero
    ('9f87d6d3-8d06-58cb-8134-0a9b1c2342d7'::uuid)   -- university-of-maine-4-h-camp-and-learning-center-at-greenland-point
), logged AS (
    INSERT INTO listing_changes (camp_id, changed_by, actor, field_name, old_value, new_value, raw_message)
    SELECT c.id, 'team', 'Claude check, approved by Andrew', 'is_day_camp', to_jsonb(FALSE), to_jsonb(TRUE),
           'Takes day and overnight campers, on the camp''s own site, read 2026-12-31'
    FROM camps c JOIN also USING (id) WHERE c.is_day_camp IS NOT TRUE AND c.verification_status <> 'camp_verified'
    RETURNING camp_id
)
UPDATE camps SET is_day_camp = TRUE, updated_at = now() WHERE id IN (SELECT camp_id FROM logged);
