-- Four more Roger Williams University camps are overnight but were typed specialty, so a search for
-- sleepaway camps missed them. Same fix as Forensic Science in 0068. Read on the camps' own pages on
-- 31 December 2026 by a Claude session, approved by Andrew by merging this. It emails no one. Safe to
-- rerun. Skips a camp whose owner has already confirmed the listing.
WITH overnight(id, quote) AS (VALUES
    ('7073dccd-f7b1-5869-9db9-1edd052645dc'::uuid,  -- Marine Biology
     'Site: "Summer Field Program students reside, double occupancy, in a contemporary, waterside residence hall."'),
    ('3428dc06-d107-5024-ab55-d70c517746b4'::uuid,  -- Construction Management
     'Site: "This fee includes the cost of tuition, room, and board."'),
    ('622cb544-582a-520e-8fc0-a3e372deb818'::uuid,  -- Entrepreneurship
     'Site: "This fee includes the cost of tuition, room, and board."'),
    ('9db10c45-f5fb-58cf-826c-ca3adb5a34b2'::uuid,  -- Architecture
     'Site: "The residential, in-person program begins Sunday afternoon"; the $6,500 fee "Includes tuition, housing, meals, and materials"')
), logged AS (
    INSERT INTO listing_changes (camp_id, changed_by, actor, field_name, old_value, new_value, raw_message)
    SELECT c.id, 'team', 'Claude check, approved by Andrew', 'camp_type', to_jsonb(c.camp_type), to_jsonb('sleepaway'::text), o.quote
    FROM camps c JOIN overnight o USING (id)
    WHERE c.camp_type <> 'sleepaway' AND c.verification_status <> 'camp_verified'
    RETURNING camp_id
)
UPDATE camps SET camp_type = 'sleepaway', is_sleepaway = TRUE, is_day_camp = FALSE, is_specialty = FALSE, updated_at = now()
WHERE id IN (SELECT camp_id FROM logged);
