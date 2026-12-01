# The public key, tried as an attacker: 1 December 2026

The site gives every visitor two values: `NEXT_PUBLIC_SUPABASE_URL` and
`NEXT_PUBLIC_SUPABASE_ANON_KEY`. This report records what those two values could reach, tried
the way an attacker would, through Supabase's own gateway. It also records the hole the probe
found and the fix.

**Bottom line.** Our own tables and functions refuse the public key, signed out and signed in.
A database built from our migrations did not: PostGIS landed in `public`, where the anon key
could rewrite or delete the coordinate table that every distance query needs. One request
breaks camp search. The live project is not exposed, because PostGIS there sits in the
`extensions` schema. Migration 0000 now builds every new database the same way, and CI runs
the attack on every pull request.

## How it was run

- A local Supabase stack (CLI 3.2.0, Postgres 17): gateway, PostgREST, GoTrue and Storage.
  Studio, Realtime and the other extras were off. Our migrations applied with
  `python -m campfinder.migrate`, 717 camps included.
- Every attack went to `http://127.0.0.1:54321` with the anon key only. The database
  connection listed the targets and checked that nothing changed.
- Two identities: signed out (the anon key as the bearer), and signed in as a throwaway account
  made through the public sign-up.
- The live project was not probed. The one read made of it was its extension list (PostGIS
  schema: `extensions`), through the Supabase connector.
- The code: `tests/test_public_key.py`. CI: the `public-key` job in
  `.github/workflows/test.yml`, which uploads every request and its answer as an artifact.

## What was tried, and the result after the fix

| Attack | Signed out | Signed in |
| --- | --- | --- |
| Read, count, insert, update and delete in all 45 tables and views in `public` and `graphql_public` (5 requests each) | 401, every one | 403, every one |
| Call our 2 functions the API serves (`ai_spend_today`, `record_ai_spend`) with every argument named | 401 | 403 |
| GraphQL schema | pg_graphql is not installed (also not on live) | Same |
| List buckets; create a bucket; list and upload in every bucket | Empty list; create refused by row-level security; no buckets exist | Same |
| Auth admin: list users, create a user, send an invite | 401 | 403 |
| Database afterwards | Every table in `public`, `graphql_public` and `storage` hashed before and after: unchanged | |

467 requests in all; none succeeded.

## The hole, before the fix

The same probe against a database built the old way, with PostGIS in `public`:

| Attack | Result |
| --- | --- |
| `DELETE /rest/v1/spatial_ref_sys?srid=eq.4326` with the anon key, signed out | **204.** Every geography query then fails with "Cannot find SRID (4326) in spatial_ref_sys", so camp search and nearest-town stop working |
| `PATCH` the same row | 204: a changed definition makes distances wrong rather than failing |
| PostGIS functions callable signed out | 189, among them `enablelongtransactions`, which creates a table |
| `REVOKE` as `postgres` | No effect: `supabase_admin` owns PostGIS's tables, so our migrations can't take the rights back |

## The fix

`migrations/0000_postgis_outside_the_api.sql` runs first on a fresh database and installs
PostGIS in `extensions`, the schema the API doesn't serve, as on the live project. Where PostGIS
is already installed it does nothing, so the live project is untouched.
`tests/test_migrations.py` fails if PostGIS is ever back in `public` or a public role reaches
anything there.

## Not covered

- **Realtime** was off in the stack. Our tables have row-level security and no grants, so its
  database-change feed would send nothing; that wasn't tested over a socket.
- **The live project's own settings**: which schemas its API serves, its storage buckets, and
  anything applied there by hand. A read-only check against live, or the full probe against a
  Supabase branch, needs Andrew's approval.
