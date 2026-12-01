-- A delivered inquiry is a camp's billing record, so it must outlive the family that asked.
-- The backend redacts it first (inquiries.service.forget_family); this keeps a delete that
-- skips the backend from removing billing fields. Decided 13 November 2026, docs/legal/retention.md.
ALTER TABLE inquiries DROP CONSTRAINT IF EXISTS inquiries_family_id_fkey;
ALTER TABLE inquiries
    ADD CONSTRAINT inquiries_family_id_fkey FOREIGN KEY (family_id) REFERENCES families(id) ON DELETE SET NULL;
