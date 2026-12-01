-- Camps that post no tuition but say families should ask for rates (Andrew, 30 November 2026).
-- Cards and the camp page say "Rates on request" for them instead of "Price not posted".
ALTER TABLE camps ADD COLUMN IF NOT EXISTS price_on_request boolean NOT NULL DEFAULT false;

-- Camp Ramaquois and Ramapo Country Day Camp both say so on their dates page (checked 30 November).
UPDATE camps SET price_on_request = true WHERE id IN ('1fa7d6e0-79ce-5a73-80ce-2ecdb8ee10c9', 'a272902f-cfef-5513-8a4e-0a8b9c3a0cf7');
INSERT INTO field_sources (camp_id, field_name, source_type, source_url, last_verified, notes) VALUES
('1fa7d6e0-79ce-5a73-80ce-2ecdb8ee10c9', 'price_on_request', 'public_web', 'https://www.campramaquois.com/about-ramaquois/dates-sessions', '2026-11-30', 'Drafted by the listing tool, checked against this page by Claude on 2026-11-27, approved by Andrew Krensky'),
('a272902f-cfef-5513-8a4e-0a8b9c3a0cf7', 'price_on_request', 'public_web', 'https://ramapocamp.com/camp-dates-sessions-transportation-lunch/', '2026-11-30', 'Drafted by the listing tool, checked against this page by Claude on 2026-11-27, approved by Andrew Krensky')
ON CONFLICT (camp_id, field_name) DO UPDATE SET camp_id = EXCLUDED.camp_id, field_name = EXCLUDED.field_name, source_type = EXCLUDED.source_type, source_url = EXCLUDED.source_url, last_verified = EXCLUDED.last_verified, notes = EXCLUDED.notes;
