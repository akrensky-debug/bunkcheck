-- PostGIS goes in the "extensions" schema, as it is on the live project, never in "public".
--
-- Supabase's API serves "public" to anyone holding the anon key. Installed there, PostGIS's
-- spatial_ref_sys table has row-level security off and grants every right to anon and
-- authenticated, and supabase_admin owns it, so our migrations can't revoke them. One
-- anonymous DELETE of SRID 4326 then breaks every distance query, and with it camp search
-- (docs/security.md, "What the public key can reach").
--
-- Runs first on a fresh database only. Where PostGIS is already installed (the live project,
-- or any database built before this file) it changes nothing.
DO '
BEGIN
    IF EXISTS (SELECT 1 FROM pg_extension WHERE extname = ''postgis'') THEN
        RETURN;
    END IF;
    CREATE SCHEMA IF NOT EXISTS extensions;
    CREATE EXTENSION postgis WITH SCHEMA extensions;
    IF NOT current_setting(''search_path'') ~ ''\mextensions\M'' THEN
        EXECUTE format(''ALTER DATABASE %I SET search_path = "$user", public, extensions'', current_database());
        PERFORM set_config(''search_path'', current_setting(''search_path'') || '', extensions'', false);
    END IF;
END';
