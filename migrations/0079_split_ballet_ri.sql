-- Split Ballet RI's Summer Dance Intensive into two listings. The Intensive (ages 12 to 22) offers housing;
-- the Intensive Jr. (ages 8 to 13) does not, so it came up wrongly in sleepaway searches. Read on the school's
-- own page on 1 January 2027 by a Claude session, approved by Andrew by merging this. It emails no one.
-- Safe to rerun. Does nothing to the Intensive once its owner has confirmed the listing.

-- 1. The Intensive Jr., as a listing of its own. Generated with campfinder.seed.import_real.

INSERT INTO camps (name, operator_name, website_url, registration_url, email, phone, street_address, city, state, zip, region, camp_type, primary_categories, secondary_categories, activities, gender_policy, age_min, age_max, grade_min, grade_max, description_short, indoor_outdoor, religious_affiliation, price_min, price_max, price_per_week, price_per, extended_care, transportation, meals_included, financial_aid, refund_policy_summary, special_needs_notes, swim_waterfront_notes, aca_accredited, aca_source_url, season_year, fees, price_on_request, license, id, slug, location, lat, lng, is_day_camp, is_sleepaway, is_specialty, stem_focus, arts_focus, sports_focus, nature_focus, verification_status, sources, last_reviewed_date, last_updated_date, is_active) VALUES
('Ballet RI Summer Dance Intensive Jr.', 'School of Ballet RI', 'https://balletri.org/sdi/', NULL, NULL, '(401) 353-1129', '825 Hope Street', 'Providence', 'RI', '02906', 'Providence, RI', 'specialty', ARRAY['performing_arts']::text[], NULL, ARRAY['ballet']::text[], NULL, 8, 13, NULL, NULL, 'Weekday ballet training at the Ballet RI studios in Providence, 9 am to 5 pm, for ages 8 to 13 with one to two years of experience. No pointe work is needed. Entry is by audition. There is no housing: dancers go home each night.', NULL, NULL, 1500, 1950, NULL, 'session', NULL, NULL, NULL, NULL, 'No refund of tuition or housing if a student withdraws before the start without a doctor''s note, and none once the program has begun. A medical withdrawal during the program may bring a 50% refund.', NULL, NULL, NULL, NULL, 2027, '[]'::jsonb, FALSE, NULL, 'f5fb6800-e983-5262-a2f9-36d0a2d5ca33', 'ballet-ri-summer-dance-intensive-jr-providence', ST_GeogFromText('SRID=4326;POINT(-71.4128 41.824)'), 41.84954, -71.39468, TRUE, FALSE, TRUE, FALSE, TRUE, FALSE, FALSE, 'unverified', ARRAY['https://balletri.org/sdi/']::text[], '2027-01-01', '2027-01-01', TRUE)
ON CONFLICT (id) DO UPDATE SET name = EXCLUDED.name, operator_name = EXCLUDED.operator_name, website_url = EXCLUDED.website_url, registration_url = EXCLUDED.registration_url, email = EXCLUDED.email, phone = EXCLUDED.phone, street_address = EXCLUDED.street_address, city = EXCLUDED.city, state = EXCLUDED.state, zip = EXCLUDED.zip, region = EXCLUDED.region, camp_type = EXCLUDED.camp_type, primary_categories = EXCLUDED.primary_categories, secondary_categories = EXCLUDED.secondary_categories, activities = EXCLUDED.activities, gender_policy = EXCLUDED.gender_policy, age_min = EXCLUDED.age_min, age_max = EXCLUDED.age_max, grade_min = EXCLUDED.grade_min, grade_max = EXCLUDED.grade_max, description_short = EXCLUDED.description_short, indoor_outdoor = EXCLUDED.indoor_outdoor, religious_affiliation = EXCLUDED.religious_affiliation, price_min = EXCLUDED.price_min, price_max = EXCLUDED.price_max, price_per_week = EXCLUDED.price_per_week, price_per = EXCLUDED.price_per, extended_care = EXCLUDED.extended_care, transportation = EXCLUDED.transportation, meals_included = EXCLUDED.meals_included, financial_aid = EXCLUDED.financial_aid, refund_policy_summary = EXCLUDED.refund_policy_summary, special_needs_notes = EXCLUDED.special_needs_notes, swim_waterfront_notes = EXCLUDED.swim_waterfront_notes, aca_accredited = EXCLUDED.aca_accredited, aca_source_url = EXCLUDED.aca_source_url, season_year = EXCLUDED.season_year, fees = EXCLUDED.fees, price_on_request = EXCLUDED.price_on_request, license = EXCLUDED.license, slug = EXCLUDED.slug, location = EXCLUDED.location, lat = EXCLUDED.lat, lng = EXCLUDED.lng, is_day_camp = EXCLUDED.is_day_camp, is_sleepaway = EXCLUDED.is_sleepaway, is_specialty = EXCLUDED.is_specialty, stem_focus = EXCLUDED.stem_focus, arts_focus = EXCLUDED.arts_focus, sports_focus = EXCLUDED.sports_focus, nature_focus = EXCLUDED.nature_focus, verification_status = EXCLUDED.verification_status, sources = EXCLUDED.sources, last_reviewed_date = EXCLUDED.last_reviewed_date, last_updated_date = EXCLUDED.last_updated_date, is_active = EXCLUDED.is_active;

DELETE FROM sessions WHERE camp_id IN ('f5fb6800-e983-5262-a2f9-36d0a2d5ca33');

DELETE FROM field_sources WHERE camp_id IN ('f5fb6800-e983-5262-a2f9-36d0a2d5ca33');

INSERT INTO sessions (id, camp_id, name, start_date, end_date, length_days, length_weeks, price, full_season, availability) VALUES
('ef8f73b7-005f-5753-8ef7-234b6672686a', 'f5fb6800-e983-5262-a2f9-36d0a2d5ca33', 'Summer Dance Intensive Jr., 3 weeks (ages 8 to 13)', '2027-07-19', '2027-08-06', 19, 2.7, 1950, FALSE, 'unknown'),
('d9634bf8-67c8-5f88-a8b0-d385031b84aa', 'f5fb6800-e983-5262-a2f9-36d0a2d5ca33', 'Summer Dance Intensive Jr., 2 weeks (ages 8 to 13)', '2027-07-19', '2027-07-30', 12, 1.7, 1500, FALSE, 'unknown')
ON CONFLICT (id) DO UPDATE SET camp_id = EXCLUDED.camp_id, name = EXCLUDED.name, start_date = EXCLUDED.start_date, end_date = EXCLUDED.end_date, length_days = EXCLUDED.length_days, length_weeks = EXCLUDED.length_weeks, price = EXCLUDED.price, full_season = EXCLUDED.full_season, availability = EXCLUDED.availability;

INSERT INTO field_sources (camp_id, field_name, source_type, source_url, last_verified, notes) VALUES
('f5fb6800-e983-5262-a2f9-36d0a2d5ca33', 'name', 'public_web', 'https://balletri.org/sdi/', '2027-01-01', 'Read again by Claude on 2027-01-01, approved by Andrew by merging.'),
('f5fb6800-e983-5262-a2f9-36d0a2d5ca33', 'operator_name', 'public_web', 'https://balletri.org/sdi/', '2027-01-01', 'Read again by Claude on 2027-01-01, approved by Andrew by merging.'),
('f5fb6800-e983-5262-a2f9-36d0a2d5ca33', 'website_url', 'public_web', 'https://balletri.org/sdi/', '2027-01-01', 'Read again by Claude on 2027-01-01, approved by Andrew by merging.'),
('f5fb6800-e983-5262-a2f9-36d0a2d5ca33', 'phone', 'public_web', 'https://balletri.org/sdi/', '2027-01-01', 'Read again by Claude on 2027-01-01, approved by Andrew by merging.'),
('f5fb6800-e983-5262-a2f9-36d0a2d5ca33', 'street_address', 'public_web', 'https://balletri.org/sdi/', '2027-01-01', 'Read again by Claude on 2027-01-01, approved by Andrew by merging.'),
('f5fb6800-e983-5262-a2f9-36d0a2d5ca33', 'city', 'public_web', 'https://balletri.org/sdi/', '2027-01-01', 'Read again by Claude on 2027-01-01, approved by Andrew by merging.'),
('f5fb6800-e983-5262-a2f9-36d0a2d5ca33', 'state', 'public_web', 'https://balletri.org/sdi/', '2027-01-01', 'Read again by Claude on 2027-01-01, approved by Andrew by merging.'),
('f5fb6800-e983-5262-a2f9-36d0a2d5ca33', 'zip', 'public_web', 'https://balletri.org/sdi/', '2027-01-01', 'Read again by Claude on 2027-01-01, approved by Andrew by merging.'),
('f5fb6800-e983-5262-a2f9-36d0a2d5ca33', 'camp_type', 'public_web', 'https://balletri.org/sdi/', '2027-01-01', 'Read again by Claude on 2027-01-01, approved by Andrew by merging.'),
('f5fb6800-e983-5262-a2f9-36d0a2d5ca33', 'primary_categories', 'public_web', 'https://balletri.org/sdi/', '2027-01-01', 'Read again by Claude on 2027-01-01, approved by Andrew by merging.'),
('f5fb6800-e983-5262-a2f9-36d0a2d5ca33', 'activities', 'public_web', 'https://balletri.org/sdi/', '2027-01-01', 'Read again by Claude on 2027-01-01, approved by Andrew by merging.'),
('f5fb6800-e983-5262-a2f9-36d0a2d5ca33', 'age_min', 'public_web', 'https://balletri.org/sdi/', '2027-01-01', 'Read again by Claude on 2027-01-01, approved by Andrew by merging.'),
('f5fb6800-e983-5262-a2f9-36d0a2d5ca33', 'age_max', 'public_web', 'https://balletri.org/sdi/', '2027-01-01', 'Read again by Claude on 2027-01-01, approved by Andrew by merging.'),
('f5fb6800-e983-5262-a2f9-36d0a2d5ca33', 'description_short', 'public_web', 'https://balletri.org/sdi/', '2027-01-01', 'Read again by Claude on 2027-01-01, approved by Andrew by merging.'),
('f5fb6800-e983-5262-a2f9-36d0a2d5ca33', 'price_min', 'public_web', 'https://balletri.org/sdi/', '2027-01-01', 'Read again by Claude on 2027-01-01, approved by Andrew by merging.'),
('f5fb6800-e983-5262-a2f9-36d0a2d5ca33', 'price_max', 'public_web', 'https://balletri.org/sdi/', '2027-01-01', 'Read again by Claude on 2027-01-01, approved by Andrew by merging.'),
('f5fb6800-e983-5262-a2f9-36d0a2d5ca33', 'price_per', 'public_web', 'https://balletri.org/sdi/', '2027-01-01', 'Read again by Claude on 2027-01-01, approved by Andrew by merging.'),
('f5fb6800-e983-5262-a2f9-36d0a2d5ca33', 'refund_policy_summary', 'public_web', 'https://balletri.org/sdi/', '2027-01-01', 'Read again by Claude on 2027-01-01, approved by Andrew by merging.'),
('f5fb6800-e983-5262-a2f9-36d0a2d5ca33', 'sessions', 'public_web', 'https://balletri.org/sdi/', '2027-01-01', 'Read again by Claude on 2027-01-01, approved by Andrew by merging.')
ON CONFLICT (camp_id, field_name) DO UPDATE SET camp_id = EXCLUDED.camp_id, field_name = EXCLUDED.field_name, source_type = EXCLUDED.source_type, source_url = EXCLUDED.source_url, last_verified = EXCLUDED.last_verified, notes = EXCLUDED.notes;

-- 2. The Intensive keeps its listing, with its own ages, price and description.
WITH change(field, old_value, new_value) AS (VALUES
    ('name', to_jsonb('Ballet RI Summer Dance Intensive and Intensive Jr.'::text), to_jsonb('Ballet RI Summer Dance Intensive'::text)),
    ('age_min', to_jsonb(8), to_jsonb(12)),
    ('price_min', to_jsonb(1500), to_jsonb(2100)),
    ('description_short', to_jsonb('Weekday ballet training at the Ballet RI studios in Providence, entered by audition. The Intensive is for ages 12 to 22 with at least three years of training, and the Intensive Jr. is for ages 8 to 13 with one to two years.'::text), to_jsonb('Weekday ballet training at the Ballet RI studios in Providence, 9 am to 5 pm, for ages 12 to 22 with at least three years of training. Entry is by audition. Dancers can live at home or in dorms at the Rhode Island School of Design. Housing costs extra and its price isn''t posted, so ask the school.'::text))
)
INSERT INTO listing_changes (camp_id, changed_by, actor, field_name, old_value, new_value, raw_message)
SELECT c.id, 'team', 'Claude check, approved by Andrew', x.field, x.old_value, x.new_value,
       'Split from the Intensive Jr., which has no housing, on the school''s own page, read 2027-01-01'
FROM camps c CROSS JOIN change x
WHERE c.id = 'e960a7aa-d5e0-5266-9599-f6dbcb8014c9' AND c.name = 'Ballet RI Summer Dance Intensive and Intensive Jr.' AND c.verification_status <> 'camp_verified';

DELETE FROM sessions s USING camps c
WHERE c.id = s.camp_id AND c.id = 'e960a7aa-d5e0-5266-9599-f6dbcb8014c9' AND c.verification_status <> 'camp_verified'
  AND s.id IN ('f01f19b7-3ade-51aa-aa3c-db885a1be73b', 'b013262f-cb4d-58eb-aa96-f86a92b0d5f8');

UPDATE camps SET name = 'Ballet RI Summer Dance Intensive', age_min = 12, price_min = 2100, updated_at = now(),
    description_short = 'Weekday ballet training at the Ballet RI studios in Providence, 9 am to 5 pm, for ages 12 to 22 with at least three years of training. Entry is by audition. Dancers can live at home or in dorms at the Rhode Island School of Design. Housing costs extra and its price isn''t posted, so ask the school.'
WHERE id = 'e960a7aa-d5e0-5266-9599-f6dbcb8014c9' AND name = 'Ballet RI Summer Dance Intensive and Intensive Jr.' AND verification_status <> 'camp_verified';
