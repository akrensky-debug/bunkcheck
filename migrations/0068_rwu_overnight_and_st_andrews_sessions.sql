-- Two fixes from checking listings against the camps' own sites on 31 December 2026, before either camp
-- gets the listing email. Checked by a Claude session, approved by Andrew by merging this. It emails
-- no one. Safe to rerun. Skips a camp whose owner has already confirmed the listing.

-- Fix 1. RWU Forensic Science is "a 1-week overnight camp" with room and board, but was typed specialty,
-- so a search for sleepaway camps missed it and a day-camps-only search kept it.
WITH old AS (
    SELECT id, camp_type FROM camps WHERE id = '6d9e13c5-7fb2-507b-ad82-9cd16e2c208b'
      AND camp_type <> 'sleepaway' AND verification_status <> 'camp_verified'
), logged AS (
    INSERT INTO listing_changes (camp_id, changed_by, actor, field_name, old_value, new_value, raw_message)
    SELECT id, 'team', 'Claude check, approved by Andrew', 'camp_type', to_jsonb(camp_type), to_jsonb('sleepaway'::text),
           'Site: "During this 1-week overnight camp"; "This fee includes the cost of tuition, room, and board."' FROM old
    RETURNING camp_id
)
UPDATE camps SET camp_type = 'sleepaway', is_sleepaway = TRUE, is_day_camp = FALSE, is_specialty = FALSE, updated_at = now()
WHERE id IN (SELECT camp_id FROM logged);

-- Fix 2. Summer at St. Andrew's says ages 3 to 17 but listed only the Voyager weeks (5 to 10). These are
-- the other programs on summeratsaintandrews.org/programs whose dates run Monday to Friday in 2027
-- (Tuesday to Friday in the July 5 week). Programs still on 2026 dates are left out.
-- 2021 has the same weekdays, but the page was last edited 16 December 2026. The page prints no weeks
-- for Rovers: its season (June 21 to August 6) comes from the home page, last edited 10 November 2026.
WITH added AS (
    INSERT INTO sessions (id, camp_id, name, start_date, end_date, length_days, length_weeks, price, availability)
    SELECT v.id, c.id, v.name, v.starts, v.ends, v.ends - v.starts + 1, round((v.ends - v.starts + 1) / 7.0, 1), v.price, 'unknown'
    FROM camps c, (VALUES
        ('164ce694-c521-5f81-a25e-0a1abde2ceea'::uuid, 'Rovers (ages 3 to 4, mornings)', DATE '2027-06-21', DATE '2027-06-25', 265),
        ('f71c6a8e-6c03-5c0a-8a7a-0ff1492a18b1'::uuid, 'Rovers (ages 3 to 4, mornings)', DATE '2027-06-28', DATE '2027-07-02', 265),
        ('92aead1f-4140-56bd-9d5b-80e6538c0a6e'::uuid, 'Rovers (ages 3 to 4, mornings), no camp July 5', DATE '2027-07-06', DATE '2027-07-09', 215),
        ('2677a5e8-c2e9-51d6-8072-e401e104ff06'::uuid, 'Rovers (ages 3 to 4, mornings)', DATE '2027-07-12', DATE '2027-07-16', 265),
        ('ad056024-dbc0-5205-85bc-48ed683e69df'::uuid, 'Rovers (ages 3 to 4, mornings)', DATE '2027-07-19', DATE '2027-07-23', 265),
        ('ab14d61d-7116-5c06-b802-47e14feddc6f'::uuid, 'Rovers (ages 3 to 4, mornings)', DATE '2027-07-26', DATE '2027-07-30', 265),
        ('1ad17e44-c6dc-57b1-be85-b9b950360c5e'::uuid, 'Rovers (ages 3 to 4, mornings)', DATE '2027-08-02', DATE '2027-08-06', 265),
        ('ecb77fdd-a702-506b-a52e-bda1bfb75ff7'::uuid, 'Lifelong Adventure: Beach Week (ages 10 to 16)', DATE '2027-06-21', DATE '2027-06-25', 485),
        ('46568fb1-d7ac-5773-b885-51f3dfec0568'::uuid, 'Adventure Camp (ages 10 to 16)', DATE '2027-06-28', DATE '2027-07-02', 485),
        ('d38527bd-68da-515f-be3b-f01597f1dd0b'::uuid, 'Lifelong Adventure (ages 10 to 16)', DATE '2027-07-12', DATE '2027-07-16', 485),
        ('365bf908-82d9-5ab1-8aca-0b6fd48176a8'::uuid, 'Adventure Camp (ages 10 to 16)', DATE '2027-07-19', DATE '2027-07-23', 485),
        ('b0a7e20e-a0a0-568c-b275-39e6fab33db4'::uuid, 'Lifelong Adventure (ages 10 to 16)', DATE '2027-07-26', DATE '2027-07-30', 485),
        ('afbeeb45-356f-586d-9a0a-aeb93cce2dd7'::uuid, 'Adventure Camp (ages 10 to 16)', DATE '2027-08-02', DATE '2027-08-06', 485),
        ('323f528b-5f3b-5658-b36e-515dc0600de2'::uuid, 'Hoops with Hart basketball (ages 6 to 16)', DATE '2027-07-26', DATE '2027-07-30', 395),
        ('1aab1cb5-4378-5821-b530-657021f37ac9'::uuid, 'Hoops with Hart basketball (ages 6 to 16)', DATE '2027-08-02', DATE '2027-08-06', 395),
        ('066dd19d-0f38-5185-8855-2976d280c4e8'::uuid, 'Squash (ages 8 to 16, mornings)', DATE '2027-07-12', DATE '2027-07-16', 310),
        ('1c99f24d-d474-575c-8443-98fff540c1b5'::uuid, 'Squash (ages 8 to 16, mornings)', DATE '2027-07-26', DATE '2027-07-30', 310),
        ('960d1fc0-f606-5823-8f3a-62371be495fc'::uuid, 'Pickleball (ages 8 to 16, mornings)', DATE '2027-06-28', DATE '2027-07-02', 310),
        ('80056b14-2650-500b-892d-a3a71a8bbf36'::uuid, 'Pickleball (ages 8 to 16, mornings)', DATE '2027-08-02', DATE '2027-08-06', 310),
        ('aabe4e5c-4269-5923-ad12-45276900175f'::uuid, 'Pickleball and Squash Mashup (ages 8 to 16, mornings)', DATE '2027-07-19', DATE '2027-07-23', 310),
        ('acd990e1-6557-52c4-98ab-983fc22559d8'::uuid, 'Strength and Conditioning, two weeks (ages 12 to 16, mornings)', DATE '2027-06-21', DATE '2027-07-02', 520),
        ('1b267436-da6a-5db0-995c-087f2bee656e'::uuid, 'Strength and Conditioning, two weeks (ages 12 to 16, mornings)', DATE '2027-07-12', DATE '2027-07-23', 520),
        ('46fc52ca-5cdd-544d-803b-642d2cf1633b'::uuid, 'Strength and Conditioning, two weeks (ages 12 to 16, mornings)', DATE '2027-08-02', DATE '2027-08-13', 520),
        ('840907b7-ce2d-5543-b4cc-be5f3b8a7d01'::uuid, 'All Sports Camp (ages 9 to 14, afternoons)', DATE '2027-07-12', DATE '2027-07-16', 260),
        ('3e53002a-e988-56b0-a230-b2feb4c02e2d'::uuid, 'Advance with Alescio Soccer (ages 6 to 12, mornings)', DATE '2027-06-28', DATE '2027-07-02', 275),
        ('8bdfef08-4f0b-53d3-855d-744bd3db1f24'::uuid, 'Ballet Tumble (ages 3 to 7, mornings)', DATE '2027-07-06', DATE '2027-07-09', 250),
        ('8476a10a-0680-5e7b-b8e2-9c4618e3d104'::uuid, 'Young Choreographers (ages 9 to 14, mornings)', DATE '2027-07-12', DATE '2027-07-16', 265),
        ('5823842e-49a6-55dc-8184-365483b3a01c'::uuid, 'Pop Dance and Acro (ages 7 to 13, mornings)', DATE '2027-07-19', DATE '2027-07-23', 265),
        ('93e1215b-b618-5cd7-a6c6-5a58066fd686'::uuid, 'Enchanted Royalty Dance (ages 3 to 7, mornings)', DATE '2027-07-26', DATE '2027-07-30', 265),
        ('b9b395e3-b3ad-53d0-9fc1-46ba55aed74c'::uuid, 'Summer Dance Project (ages 6 to 13)', DATE '2027-08-02', DATE '2027-08-06', 460),
        ('e4a198ed-499a-53c9-b69f-1fd3901c1471'::uuid, 'Level Up: VR Adventure (ages 11 to 14, afternoons)', DATE '2027-07-06', DATE '2027-07-09', 325),
        ('2b929ae3-3b8c-5836-b019-57533a089700'::uuid, 'Chess Camp, half day (ages 5 to 14)', DATE '2027-07-06', DATE '2027-07-09', 310),
        ('b1303513-cd35-5ee2-adeb-8862aee6d099'::uuid, 'Chess Camp, full day (ages 5 to 14)', DATE '2027-07-06', DATE '2027-07-09', 485),
        ('236dc318-c110-5be4-8dfb-70f47834bc76'::uuid, 'Chess Camp, half day (ages 5 to 14)', DATE '2027-07-19', DATE '2027-07-23', 310),
        ('5223bf28-1d0e-510b-a1d9-8bb020f42e0a'::uuid, 'Chess Camp, full day (ages 5 to 14)', DATE '2027-07-19', DATE '2027-07-23', 485)
    ) AS v(id, name, starts, ends, price)
    WHERE c.id = 'a2cc1e51-bb8f-5db5-987b-9fab2a072d67' AND c.verification_status <> 'camp_verified'
    ON CONFLICT DO NOTHING
    RETURNING id, camp_id, name, price
)
INSERT INTO listing_changes (camp_id, session_id, changed_by, actor, field_name, old_value, new_value, raw_message)
SELECT camp_id, id, 'team', 'Claude check, approved by Andrew', 'session_added', NULL, to_jsonb(price),
       name || ', from summeratsaintandrews.org/programs, read 2026-12-31' FROM added;

-- The $495 top price came from arts camps dated June 22 to 26, which is Monday to Friday in 2026.
-- The highest weekly price with 2027 dates is $485.
WITH old AS (
    SELECT id, price_max FROM camps WHERE id = 'a2cc1e51-bb8f-5db5-987b-9fab2a072d67'
      AND price_max = 495 AND verification_status <> 'camp_verified'
), logged AS (
    INSERT INTO listing_changes (camp_id, changed_by, actor, field_name, old_value, new_value, raw_message)
    SELECT id, 'team', 'Claude check, approved by Andrew', 'price_max', to_jsonb(price_max), to_jsonb(485),
           'Site: Adventure "Cost: $485.00 per week"; the $495 arts camps still show 2026 dates' FROM old
    RETURNING camp_id
)
UPDATE camps SET price_max = 485, updated_at = now() WHERE id IN (SELECT camp_id FROM logged);
