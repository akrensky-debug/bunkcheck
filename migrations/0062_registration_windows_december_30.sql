-- Registration opening dates from each camp's own site (48 camps, 46 verified).
-- Each row's notes say who verified it. Generated from data/registration/windows.json by
-- campfinder.seed.registration_windows. Safe to run again: owner-confirmed dates and
-- camps with another window for the season are left alone.

INSERT INTO registration_windows (id, camp_id, session_id, opens_at, closes_at, source_url, verified, notes, updated_at)
SELECT '434fc070-8fe6-5aba-9749-2df8fb36d524'::uuid, 'c449c0bc-c7ef-5ac1-87a2-9344beb7167a'::uuid, NULL, '2026-09-15T00:00:00-04:00'::timestamptz, NULL::timestamptz, 'https://www.campfuller.org/registration', TRUE, 'From the camp''s site, checked 2026-12-22: "REGISTER FOR CAMP FULLER 2027 Open September 15th for 2 week program Open November 1st for 1 week Program"; date is for everyone (2 week program); earlier: one week program opened November 1 (2026-11-01); 2027 pricing applies from Nov. 1 on; day only, no time given; Year not printed next to the dates; under the 2027 heading both dates are already past (Sept 15 and Nov 1, 2026), registration is open now. The early-bird wording from 12 Nov is no longer on the page; it now says ''2027 PRICING (Price on Nov. 1st moving forward)''. Re-read on the camp''s own page by a Claude session on 2026-12-22, not by a person; approved by Andrew by merging this; verified by Bunkcheck on 2026-12-22', now()
WHERE EXISTS (SELECT 1 FROM camps WHERE id = 'c449c0bc-c7ef-5ac1-87a2-9344beb7167a'::uuid)
  AND NOT EXISTS (SELECT 1 FROM registration_windows o WHERE o.camp_id = 'c449c0bc-c7ef-5ac1-87a2-9344beb7167a'::uuid
      AND o.session_id IS NULL AND o.id <> '434fc070-8fe6-5aba-9749-2df8fb36d524'::uuid
      AND o.opens_at >= '2026-07-01T00:00:00+00:00'::timestamptz AND o.opens_at < '2027-09-01T00:00:00+00:00'::timestamptz)
ON CONFLICT (id) DO UPDATE SET opens_at = EXCLUDED.opens_at, closes_at = EXCLUDED.closes_at,
  source_url = EXCLUDED.source_url, verified = EXCLUDED.verified, notes = EXCLUDED.notes, updated_at = now()
  WHERE registration_windows.notes IS NULL OR registration_windows.notes NOT LIKE 'From the owner%';

INSERT INTO registration_windows (id, camp_id, session_id, opens_at, closes_at, source_url, verified, notes, updated_at)
SELECT '6d0253e3-f5e4-5399-a26b-1176b61379c2'::uuid, 'b1eac234-94e7-57d9-8a58-e081533f5e40'::uuid, NULL, '2026-11-01T00:00:00-04:00'::timestamptz, NULL::timestamptz, 'https://kidstocktheater.com/summer-2027/', FALSE, 'From the camp''s site, checked 2026-11-13: "SAVE 20%! SUMMER 2027 Early Bird Registration is OPEN! ... Limited spots available starting November 1. Offer applies to SUMMERSTAGE 2027 Full Weeks only."; date is for everyone (Early Bird registration); earlier: Early Bird: save 20% on full week tuition when a family registers for two or more summer weeks, limited spots from November 1; day only, no time given; Year not printed for November 1; registration is already open, so it is November 1, 2026 (past)', now()
WHERE EXISTS (SELECT 1 FROM camps WHERE id = 'b1eac234-94e7-57d9-8a58-e081533f5e40'::uuid)
  AND NOT EXISTS (SELECT 1 FROM registration_windows o WHERE o.camp_id = 'b1eac234-94e7-57d9-8a58-e081533f5e40'::uuid
      AND o.session_id IS NULL AND o.id <> '6d0253e3-f5e4-5399-a26b-1176b61379c2'::uuid
      AND o.opens_at >= '2026-07-01T00:00:00+00:00'::timestamptz AND o.opens_at < '2027-09-01T00:00:00+00:00'::timestamptz)
ON CONFLICT (id) DO UPDATE SET opens_at = EXCLUDED.opens_at, closes_at = EXCLUDED.closes_at,
  source_url = EXCLUDED.source_url, verified = EXCLUDED.verified, notes = EXCLUDED.notes, updated_at = now()
  WHERE registration_windows.notes IS NULL OR registration_windows.notes NOT LIKE 'From the owner%';

INSERT INTO registration_windows (id, camp_id, session_id, opens_at, closes_at, source_url, verified, notes, updated_at)
SELECT 'fad5dc80-6f19-50b4-a478-05874ee5e11f'::uuid, '1f03be5e-6d27-5161-859f-51cc2e1dfa78'::uuid, NULL, '2026-11-06T00:00:00-05:00'::timestamptz, NULL::timestamptz, 'https://www.runningbrook.org/summer-family-resources/important-dates', TRUE, 'From the camp''s site, checked 2026-12-22: "November 1, 2026 First day for returning families to register for the 2027 season November 6, 2026 First day for new families to register for the 2027 season"; date is for new families; earlier: returning families 2026-11-01; day only, no time given; Both dates already past; registration is open. Re-read on the camp''s own page by a Claude session on 2026-12-22, not by a person; approved by Andrew by merging this; verified by Bunkcheck on 2026-12-22', now()
WHERE EXISTS (SELECT 1 FROM camps WHERE id = '1f03be5e-6d27-5161-859f-51cc2e1dfa78'::uuid)
  AND NOT EXISTS (SELECT 1 FROM registration_windows o WHERE o.camp_id = '1f03be5e-6d27-5161-859f-51cc2e1dfa78'::uuid
      AND o.session_id IS NULL AND o.id <> 'fad5dc80-6f19-50b4-a478-05874ee5e11f'::uuid
      AND o.opens_at >= '2026-07-01T00:00:00+00:00'::timestamptz AND o.opens_at < '2027-09-01T00:00:00+00:00'::timestamptz)
ON CONFLICT (id) DO UPDATE SET opens_at = EXCLUDED.opens_at, closes_at = EXCLUDED.closes_at,
  source_url = EXCLUDED.source_url, verified = EXCLUDED.verified, notes = EXCLUDED.notes, updated_at = now()
  WHERE registration_windows.notes IS NULL OR registration_windows.notes NOT LIKE 'From the owner%';

INSERT INTO registration_windows (id, camp_id, session_id, opens_at, closes_at, source_url, verified, notes, updated_at)
SELECT '6b77b043-ae4a-51c1-96b0-975699b66e0f'::uuid, 'b83ad80f-cea5-5304-bad3-962937ad66c7'::uuid, NULL, '2026-11-19T00:00:00-05:00'::timestamptz, NULL::timestamptz, 'https://www.dextersouthfield.org/summer', TRUE, 'From the camp''s site, checked 2026-12-22: "We look forward to welcoming your family back for our 2027 season. Registration will open for returning families on November 17 and new families on November 19."; date is for new families; earlier: returning families 2026-11-17; day only, no time given; Year and weekday not printed; 2026 inferred because the sentence is about the 2027 season and November 17/19 2026 are the next occurrences. No time given. Open as of 22 December 2026: the page now says ''We look forward to welcoming your family back for our 2027 season. Registration is now open!'' The quote is from the 13 November read. Re-read on the camp''s own page by a Claude session on 2026-12-22, not by a person; approved by Andrew by merging this; verified by Bunkcheck on 2026-12-22', now()
WHERE EXISTS (SELECT 1 FROM camps WHERE id = 'b83ad80f-cea5-5304-bad3-962937ad66c7'::uuid)
  AND NOT EXISTS (SELECT 1 FROM registration_windows o WHERE o.camp_id = 'b83ad80f-cea5-5304-bad3-962937ad66c7'::uuid
      AND o.session_id IS NULL AND o.id <> '6b77b043-ae4a-51c1-96b0-975699b66e0f'::uuid
      AND o.opens_at >= '2026-07-01T00:00:00+00:00'::timestamptz AND o.opens_at < '2027-09-01T00:00:00+00:00'::timestamptz)
ON CONFLICT (id) DO UPDATE SET opens_at = EXCLUDED.opens_at, closes_at = EXCLUDED.closes_at,
  source_url = EXCLUDED.source_url, verified = EXCLUDED.verified, notes = EXCLUDED.notes, updated_at = now()
  WHERE registration_windows.notes IS NULL OR registration_windows.notes NOT LIKE 'From the owner%';

INSERT INTO registration_windows (id, camp_id, session_id, opens_at, closes_at, source_url, verified, notes, updated_at)
SELECT '7656d23b-546e-53c7-a91c-852dc0c7e02e'::uuid, 'a7f3e796-3acb-547b-97a7-701edb723524'::uuid, NULL, '2026-11-19T10:00:00-05:00'::timestamptz, NULL::timestamptz, 'https://wheelersummercamp.com/familyinfo/tuition/', TRUE, 'From the camp''s site, checked 2026-11-16: "Registration for 2027 is set to open November 19, 2026 at 10 am!"; date is for everyone (first come, first served); Verified by Bunkcheck re-reading the camp''s own page on 2026-11-16, not by a person; verified by Bunkcheck on 2026-11-16', now()
WHERE EXISTS (SELECT 1 FROM camps WHERE id = 'a7f3e796-3acb-547b-97a7-701edb723524'::uuid)
  AND NOT EXISTS (SELECT 1 FROM registration_windows o WHERE o.camp_id = 'a7f3e796-3acb-547b-97a7-701edb723524'::uuid
      AND o.session_id IS NULL AND o.id <> '7656d23b-546e-53c7-a91c-852dc0c7e02e'::uuid
      AND o.opens_at >= '2026-07-01T00:00:00+00:00'::timestamptz AND o.opens_at < '2027-09-01T00:00:00+00:00'::timestamptz)
ON CONFLICT (id) DO UPDATE SET opens_at = EXCLUDED.opens_at, closes_at = EXCLUDED.closes_at,
  source_url = EXCLUDED.source_url, verified = EXCLUDED.verified, notes = EXCLUDED.notes, updated_at = now()
  WHERE registration_windows.notes IS NULL OR registration_windows.notes NOT LIKE 'From the owner%';

INSERT INTO registration_windows (id, camp_id, session_id, opens_at, closes_at, source_url, verified, notes, updated_at)
SELECT 'a15840c4-830a-5fd1-96fc-cd5eefcdf4a8'::uuid, '90ac86cd-d1fb-5f30-a0d9-669f743cf8d1'::uuid, NULL, '2026-12-01T00:00:00-05:00'::timestamptz, NULL::timestamptz, 'https://www.providencecountryday.org/life-at-pcd/summer-at-pcd', TRUE, 'From the camp''s site, checked 2026-11-13: "Registration for summer 2027 will open on December 1, 2026. Check back soon for the complete schedule of camp offerings."; day only, no time given; No time given. Open as of 3 December 2026: the ''will open on December 1, 2026'' line is gone and the page now shows ''Register for Summer Camp'' and the 2027 schedule. Checked by Andrew Krensky; verified by Andrew Krensky on 2026-12-03', now()
WHERE EXISTS (SELECT 1 FROM camps WHERE id = '90ac86cd-d1fb-5f30-a0d9-669f743cf8d1'::uuid)
  AND NOT EXISTS (SELECT 1 FROM registration_windows o WHERE o.camp_id = '90ac86cd-d1fb-5f30-a0d9-669f743cf8d1'::uuid
      AND o.session_id IS NULL AND o.id <> 'a15840c4-830a-5fd1-96fc-cd5eefcdf4a8'::uuid
      AND o.opens_at >= '2026-07-01T00:00:00+00:00'::timestamptz AND o.opens_at < '2027-09-01T00:00:00+00:00'::timestamptz)
ON CONFLICT (id) DO UPDATE SET opens_at = EXCLUDED.opens_at, closes_at = EXCLUDED.closes_at,
  source_url = EXCLUDED.source_url, verified = EXCLUDED.verified, notes = EXCLUDED.notes, updated_at = now()
  WHERE registration_windows.notes IS NULL OR registration_windows.notes NOT LIKE 'From the owner%';

INSERT INTO registration_windows (id, camp_id, session_id, opens_at, closes_at, source_url, verified, notes, updated_at)
SELECT 'ab1a7cb8-7078-512f-a9ef-7350dd39a44b'::uuid, '2be53731-b636-525c-be0f-6074ee82a49a'::uuid, NULL, '2026-12-03T18:00:00-05:00'::timestamptz, NULL::timestamptz, 'https://www.derbyacademy.org/summer2026', TRUE, 'From the camp''s site, checked 2026-12-22: "Registration Opens December 3 Stay tuned for registration opening on Thursday, December 3, 2026 at 6:00 PM."; Time changed from 7:00 PM to 6:00 PM. The ''Registration opens 12/3 at 7:00 PM'' line we quoted is gone from the programs pages (/summer2026/programs-and-tuition and .../summer-arts). Two Derby pages now say 6:00 PM: the summer home page above and /summer2026/about (''Registration will open Thursday, December 3, 2026 at 6:00 PM.''). One registration for all Derby summer programs. Open as of 22 December 2026: the page now says ''Registration is Open!'' with a 2027 Camp Guide. The quote is from the 13 November read. Re-read on the camp''s own page by a Claude session on 2026-12-22, not by a person; approved by Andrew by merging this; verified by Bunkcheck on 2026-12-22', now()
WHERE EXISTS (SELECT 1 FROM camps WHERE id = '2be53731-b636-525c-be0f-6074ee82a49a'::uuid)
  AND NOT EXISTS (SELECT 1 FROM registration_windows o WHERE o.camp_id = '2be53731-b636-525c-be0f-6074ee82a49a'::uuid
      AND o.session_id IS NULL AND o.id <> 'ab1a7cb8-7078-512f-a9ef-7350dd39a44b'::uuid
      AND o.opens_at >= '2026-07-01T00:00:00+00:00'::timestamptz AND o.opens_at < '2027-09-01T00:00:00+00:00'::timestamptz)
ON CONFLICT (id) DO UPDATE SET opens_at = EXCLUDED.opens_at, closes_at = EXCLUDED.closes_at,
  source_url = EXCLUDED.source_url, verified = EXCLUDED.verified, notes = EXCLUDED.notes, updated_at = now()
  WHERE registration_windows.notes IS NULL OR registration_windows.notes NOT LIKE 'From the owner%';

INSERT INTO registration_windows (id, camp_id, session_id, opens_at, closes_at, source_url, verified, notes, updated_at)
SELECT '49e81fef-ef42-522f-8018-ba167ef463cf'::uuid, '76231546-08e8-56c6-8c2f-400005de19e5'::uuid, NULL, '2026-12-03T18:00:00-05:00'::timestamptz, NULL::timestamptz, 'https://www.derbyacademy.org/summer2026', TRUE, 'From the camp''s site, checked 2026-12-22: "Registration Opens December 3 Stay tuned for registration opening on Thursday, December 3, 2026 at 6:00 PM."; Time changed from 7:00 PM to 6:00 PM. The ''Registration opens 12/3 at 7:00 PM'' line we quoted is gone from the programs pages (/summer2026/programs-and-tuition and .../summer-arts). Two Derby pages now say 6:00 PM: the summer home page above and /summer2026/about (''Registration will open Thursday, December 3, 2026 at 6:00 PM.''). One registration for all Derby summer programs. Open as of 22 December 2026: the page now says ''Registration is Open!'' with a 2027 Camp Guide. The quote is from the 13 November read. Re-read on the camp''s own page by a Claude session on 2026-12-22, not by a person; approved by Andrew by merging this; verified by Bunkcheck on 2026-12-22', now()
WHERE EXISTS (SELECT 1 FROM camps WHERE id = '76231546-08e8-56c6-8c2f-400005de19e5'::uuid)
  AND NOT EXISTS (SELECT 1 FROM registration_windows o WHERE o.camp_id = '76231546-08e8-56c6-8c2f-400005de19e5'::uuid
      AND o.session_id IS NULL AND o.id <> '49e81fef-ef42-522f-8018-ba167ef463cf'::uuid
      AND o.opens_at >= '2026-07-01T00:00:00+00:00'::timestamptz AND o.opens_at < '2027-09-01T00:00:00+00:00'::timestamptz)
ON CONFLICT (id) DO UPDATE SET opens_at = EXCLUDED.opens_at, closes_at = EXCLUDED.closes_at,
  source_url = EXCLUDED.source_url, verified = EXCLUDED.verified, notes = EXCLUDED.notes, updated_at = now()
  WHERE registration_windows.notes IS NULL OR registration_windows.notes NOT LIKE 'From the owner%';

INSERT INTO registration_windows (id, camp_id, session_id, opens_at, closes_at, source_url, verified, notes, updated_at)
SELECT '0a6153f0-faea-5a73-bc3e-caa52b5b55d9'::uuid, '7cb54608-0b60-5864-8133-10633f38a310'::uuid, NULL, '2026-12-04T12:00:00-05:00'::timestamptz, NULL::timestamptz, 'https://www.summeratpark.org/', TRUE, 'From the camp''s site, checked 2026-12-22: "Registration Opens for Returning Families: Wednesday, 12/02/2026 at 12:00PM Registration Opens for New Families: Friday, 12/04/2026 at 12:00PM"; date is for new families; earlier: returning families 2026-12-02 12:00; Weekdays match the dates. Same page lists a separate Swim Club at Park registration ''Wednesday, 12/14/2026 at 06:00PM'', but 14 Dec 2026 is a Monday, so that line has a weekday/date mismatch (not our camp''s date). The 2027 camp dates also say ''No Camp: Friday, 7/5/2027'' though 5 July 2027 is a Monday. Re-read on the camp''s own page by a Claude session on 2026-12-22, not by a person; approved by Andrew by merging this; verified by Bunkcheck on 2026-12-22', now()
WHERE EXISTS (SELECT 1 FROM camps WHERE id = '7cb54608-0b60-5864-8133-10633f38a310'::uuid)
  AND NOT EXISTS (SELECT 1 FROM registration_windows o WHERE o.camp_id = '7cb54608-0b60-5864-8133-10633f38a310'::uuid
      AND o.session_id IS NULL AND o.id <> '0a6153f0-faea-5a73-bc3e-caa52b5b55d9'::uuid
      AND o.opens_at >= '2026-07-01T00:00:00+00:00'::timestamptz AND o.opens_at < '2027-09-01T00:00:00+00:00'::timestamptz)
ON CONFLICT (id) DO UPDATE SET opens_at = EXCLUDED.opens_at, closes_at = EXCLUDED.closes_at,
  source_url = EXCLUDED.source_url, verified = EXCLUDED.verified, notes = EXCLUDED.notes, updated_at = now()
  WHERE registration_windows.notes IS NULL OR registration_windows.notes NOT LIKE 'From the owner%';

INSERT INTO registration_windows (id, camp_id, session_id, opens_at, closes_at, source_url, verified, notes, updated_at)
SELECT '800d23e6-bbcd-5f7f-b3e8-8f3d48cc2e23'::uuid, 'e15de38d-b1e9-5ffc-bb80-adbbc8f4c250'::uuid, NULL, '2026-12-08T00:00:00-05:00'::timestamptz, NULL::timestamptz, 'https://www.mfa.org/programs/studio-art-classes/kids', TRUE, 'From the camp''s site, checked 2026-12-22: "Summer 2027On sale December 8"; date is for everyone (classes go on sale); day only, no time given; Year and weekday not printed; December 8, 2026 inferred because Fall 2026, Winter 2027 and February Vacation 2027 are already ''On sale now''. No time given. On sale as of 22 December 2026: the page now lists ''Summer 2027 | On sale now''. The quote is from the 13 November read. Re-read on the camp''s own page by a Claude session on 2026-12-22, not by a person; approved by Andrew by merging this; verified by Bunkcheck on 2026-12-22', now()
WHERE EXISTS (SELECT 1 FROM camps WHERE id = 'e15de38d-b1e9-5ffc-bb80-adbbc8f4c250'::uuid)
  AND NOT EXISTS (SELECT 1 FROM registration_windows o WHERE o.camp_id = 'e15de38d-b1e9-5ffc-bb80-adbbc8f4c250'::uuid
      AND o.session_id IS NULL AND o.id <> '800d23e6-bbcd-5f7f-b3e8-8f3d48cc2e23'::uuid
      AND o.opens_at >= '2026-07-01T00:00:00+00:00'::timestamptz AND o.opens_at < '2027-09-01T00:00:00+00:00'::timestamptz)
ON CONFLICT (id) DO UPDATE SET opens_at = EXCLUDED.opens_at, closes_at = EXCLUDED.closes_at,
  source_url = EXCLUDED.source_url, verified = EXCLUDED.verified, notes = EXCLUDED.notes, updated_at = now()
  WHERE registration_windows.notes IS NULL OR registration_windows.notes NOT LIKE 'From the owner%';

INSERT INTO registration_windows (id, camp_id, session_id, opens_at, closes_at, source_url, verified, notes, updated_at)
SELECT '6e933de8-2597-5d2d-87e8-4d9d2d6a8675'::uuid, 'f0f8efd1-3bdb-5615-b662-b49ddba5709f'::uuid, NULL, '2026-12-10T10:00:00-05:00'::timestamptz, NULL::timestamptz, 'https://wsymca.org/camp-chickami', TRUE, 'From the camp''s site, checked 2026-12-22: "Summer 2027 Registration Dates Overnight camp registration: November 2, 2026 at 10AM Day camp returning camper registration: December 3, 2026 at 10AM Day camp open registration: December 10, 2026 at 10AM"; date is for everyone (day camp open registration); earlier: returning day campers 2026-12-03 10:00 (overnight camp registration opened 2026-11-02 10:00); Open as of 22 December 2026: the page now says ''Summer 2027 Registration Is Now Open''. The quote is from the 13 November read. Re-read on the camp''s own page by a Claude session on 2026-12-22, not by a person; approved by Andrew by merging this; verified by Bunkcheck on 2026-12-22', now()
WHERE EXISTS (SELECT 1 FROM camps WHERE id = 'f0f8efd1-3bdb-5615-b662-b49ddba5709f'::uuid)
  AND NOT EXISTS (SELECT 1 FROM registration_windows o WHERE o.camp_id = 'f0f8efd1-3bdb-5615-b662-b49ddba5709f'::uuid
      AND o.session_id IS NULL AND o.id <> '6e933de8-2597-5d2d-87e8-4d9d2d6a8675'::uuid
      AND o.opens_at >= '2026-07-01T00:00:00+00:00'::timestamptz AND o.opens_at < '2027-09-01T00:00:00+00:00'::timestamptz)
ON CONFLICT (id) DO UPDATE SET opens_at = EXCLUDED.opens_at, closes_at = EXCLUDED.closes_at,
  source_url = EXCLUDED.source_url, verified = EXCLUDED.verified, notes = EXCLUDED.notes, updated_at = now()
  WHERE registration_windows.notes IS NULL OR registration_windows.notes NOT LIKE 'From the owner%';

INSERT INTO registration_windows (id, camp_id, session_id, opens_at, closes_at, source_url, verified, notes, updated_at)
SELECT '866b4133-5535-5ce6-817d-132421060338'::uuid, '652e2217-2479-5064-9df3-c87f2491b2e4'::uuid, NULL, '2026-12-10T10:00:00-05:00'::timestamptz, NULL::timestamptz, 'https://wsymca.org/camp-pikati', TRUE, 'From the camp''s site, checked 2026-12-22: "Summer 2027 Registration Dates Overnight camp registration: November 2, 2026 at 10AM Day camp returning camper registration: December 3, 2026 at 10AM Day camp open registration: December 10, 2026 at 10AM"; date is for everyone (day camp open registration); earlier: returning day campers 2026-12-03 10:00 (overnight camp registration opened 2026-11-02 10:00); Open as of 22 December 2026: the page now says ''Summer 2027 Registration Is Now Open''. The quote is from the 13 November read. Re-read on the camp''s own page by a Claude session on 2026-12-22, not by a person; approved by Andrew by merging this; verified by Bunkcheck on 2026-12-22', now()
WHERE EXISTS (SELECT 1 FROM camps WHERE id = '652e2217-2479-5064-9df3-c87f2491b2e4'::uuid)
  AND NOT EXISTS (SELECT 1 FROM registration_windows o WHERE o.camp_id = '652e2217-2479-5064-9df3-c87f2491b2e4'::uuid
      AND o.session_id IS NULL AND o.id <> '866b4133-5535-5ce6-817d-132421060338'::uuid
      AND o.opens_at >= '2026-07-01T00:00:00+00:00'::timestamptz AND o.opens_at < '2027-09-01T00:00:00+00:00'::timestamptz)
ON CONFLICT (id) DO UPDATE SET opens_at = EXCLUDED.opens_at, closes_at = EXCLUDED.closes_at,
  source_url = EXCLUDED.source_url, verified = EXCLUDED.verified, notes = EXCLUDED.notes, updated_at = now()
  WHERE registration_windows.notes IS NULL OR registration_windows.notes NOT LIKE 'From the owner%';

INSERT INTO registration_windows (id, camp_id, session_id, opens_at, closes_at, source_url, verified, notes, updated_at)
SELECT '9e44520f-dd4a-5219-aeae-4f386152b748'::uuid, 'cb1b6d2d-672c-5430-895a-183db266bde3'::uuid, NULL, '2026-12-28T00:00:00-05:00'::timestamptz, '2027-01-31T23:59:00-05:00'::timestamptz, 'https://sailnewport.org/youth-sailing-programs/youth-instruction/', TRUE, 'From the camp''s site, checked 2026-12-22: "The 2027  application will be available December 28, 2026.  All applications received as of January 31, 2027, will be placed in classes based on experience, age, and size.  Families will be notified of placements on or by February 5, 2027."; date is for applications (placement, not first come); day only, no time given; Also: ''The initial application period runs December 28, 2026 – January 31, 2027'' and ''Applications are not managed on a first come, first in basis.'' An alert should say applications open, not that spots go first come. Re-read on the camp''s own page by a Claude session on 2026-12-22, not by a person; approved by Andrew by merging this; verified by Bunkcheck on 2026-12-22', now()
WHERE EXISTS (SELECT 1 FROM camps WHERE id = 'cb1b6d2d-672c-5430-895a-183db266bde3'::uuid)
  AND NOT EXISTS (SELECT 1 FROM registration_windows o WHERE o.camp_id = 'cb1b6d2d-672c-5430-895a-183db266bde3'::uuid
      AND o.session_id IS NULL AND o.id <> '9e44520f-dd4a-5219-aeae-4f386152b748'::uuid
      AND o.opens_at >= '2026-07-01T00:00:00+00:00'::timestamptz AND o.opens_at < '2027-09-01T00:00:00+00:00'::timestamptz)
ON CONFLICT (id) DO UPDATE SET opens_at = EXCLUDED.opens_at, closes_at = EXCLUDED.closes_at,
  source_url = EXCLUDED.source_url, verified = EXCLUDED.verified, notes = EXCLUDED.notes, updated_at = now()
  WHERE registration_windows.notes IS NULL OR registration_windows.notes NOT LIKE 'From the owner%';

INSERT INTO registration_windows (id, camp_id, session_id, opens_at, closes_at, source_url, verified, notes, updated_at)
SELECT '4a07e953-54bd-57f4-b360-def368ef86a7'::uuid, '7dca1335-c82b-5714-879d-1b84361acbdc'::uuid, NULL, '2027-01-02T00:00:00-05:00'::timestamptz, NULL::timestamptz, 'https://www.studioplayground.org/summercamp', TRUE, 'From the camp''s site, checked 2026-12-22: "Session 1: June 28 — July 1, 2027 Session 2: August 16—20, 2027 Registration opens January 2nd. We encourage early registration due to limited availability."; day only, no time given; Year and weekday not printed for January 2nd; 2027 inferred from the Summer 2027 sessions on the same page. No time given. Re-read on the camp''s own page by a Claude session on 2026-12-22, not by a person; approved by Andrew by merging this; verified by Bunkcheck on 2026-12-22', now()
WHERE EXISTS (SELECT 1 FROM camps WHERE id = '7dca1335-c82b-5714-879d-1b84361acbdc'::uuid)
  AND NOT EXISTS (SELECT 1 FROM registration_windows o WHERE o.camp_id = '7dca1335-c82b-5714-879d-1b84361acbdc'::uuid
      AND o.session_id IS NULL AND o.id <> '4a07e953-54bd-57f4-b360-def368ef86a7'::uuid
      AND o.opens_at >= '2026-07-01T00:00:00+00:00'::timestamptz AND o.opens_at < '2027-09-01T00:00:00+00:00'::timestamptz)
ON CONFLICT (id) DO UPDATE SET opens_at = EXCLUDED.opens_at, closes_at = EXCLUDED.closes_at,
  source_url = EXCLUDED.source_url, verified = EXCLUDED.verified, notes = EXCLUDED.notes, updated_at = now()
  WHERE registration_windows.notes IS NULL OR registration_windows.notes NOT LIKE 'From the owner%';

INSERT INTO registration_windows (id, camp_id, session_id, opens_at, closes_at, source_url, verified, notes, updated_at)
SELECT '34a03538-3854-5de8-9f6d-feebd531a691'::uuid, 'aabf3101-0ef9-5b83-b699-7b878cd4327b'::uuid, NULL, '2027-01-07T00:00:00-05:00'::timestamptz, NULL::timestamptz, 'https://thetrustees.org/program/farmer-forester-chef/', TRUE, 'From the camp''s site, checked 2026-12-22: "2027 Registration Begins Thursday, January 7, 2027 ... [portal] Trustees Members are eligible for early bird registration starting in January and the YMCA''s member discount."; earlier: Trustees members: early bird starting in January (day not stated); day only, no time given; The page loaded on 22 December and still says January 7, 2027. Re-read on the camp''s own page by a Claude session on 2026-12-22, not by a person; approved by Andrew by merging this; verified by Bunkcheck on 2026-12-22', now()
WHERE EXISTS (SELECT 1 FROM camps WHERE id = 'aabf3101-0ef9-5b83-b699-7b878cd4327b'::uuid)
  AND NOT EXISTS (SELECT 1 FROM registration_windows o WHERE o.camp_id = 'aabf3101-0ef9-5b83-b699-7b878cd4327b'::uuid
      AND o.session_id IS NULL AND o.id <> '34a03538-3854-5de8-9f6d-feebd531a691'::uuid
      AND o.opens_at >= '2026-07-01T00:00:00+00:00'::timestamptz AND o.opens_at < '2027-09-01T00:00:00+00:00'::timestamptz)
ON CONFLICT (id) DO UPDATE SET opens_at = EXCLUDED.opens_at, closes_at = EXCLUDED.closes_at,
  source_url = EXCLUDED.source_url, verified = EXCLUDED.verified, notes = EXCLUDED.notes, updated_at = now()
  WHERE registration_windows.notes IS NULL OR registration_windows.notes NOT LIKE 'From the owner%';

INSERT INTO registration_windows (id, camp_id, session_id, opens_at, closes_at, source_url, verified, notes, updated_at)
SELECT '45ce2585-9633-5cee-adc5-0a5ed0bc5aab'::uuid, '3e717071-930a-5a55-86ea-2d79ce1c5693'::uuid, NULL, '2027-01-07T00:00:00-05:00'::timestamptz, NULL::timestamptz, 'https://thetrustees.org/program/south-shore-camps/', TRUE, 'From the camp''s site, checked 2026-12-22: "2027 Registration Begins Thursday, January 7, 2027 [portal https://trusteescampsouthshore.campbrainregistration.com/: ''Registration & Financial Assistance Applications for Summer 2027 will open in January.'']"; day only, no time given; The page loaded on 22 December and still says January 7, 2027. Re-read on the camp''s own page by a Claude session on 2026-12-22, not by a person; approved by Andrew by merging this; verified by Bunkcheck on 2026-12-22', now()
WHERE EXISTS (SELECT 1 FROM camps WHERE id = '3e717071-930a-5a55-86ea-2d79ce1c5693'::uuid)
  AND NOT EXISTS (SELECT 1 FROM registration_windows o WHERE o.camp_id = '3e717071-930a-5a55-86ea-2d79ce1c5693'::uuid
      AND o.session_id IS NULL AND o.id <> '45ce2585-9633-5cee-adc5-0a5ed0bc5aab'::uuid
      AND o.opens_at >= '2026-07-01T00:00:00+00:00'::timestamptz AND o.opens_at < '2027-09-01T00:00:00+00:00'::timestamptz)
ON CONFLICT (id) DO UPDATE SET opens_at = EXCLUDED.opens_at, closes_at = EXCLUDED.closes_at,
  source_url = EXCLUDED.source_url, verified = EXCLUDED.verified, notes = EXCLUDED.notes, updated_at = now()
  WHERE registration_windows.notes IS NULL OR registration_windows.notes NOT LIKE 'From the owner%';

INSERT INTO registration_windows (id, camp_id, session_id, opens_at, closes_at, source_url, verified, notes, updated_at)
SELECT '90e1b000-9a08-568b-98d9-c4c955bb1fd5'::uuid, 'ab567b2b-2f35-5550-ad0b-c378b01b6ac4'::uuid, NULL, '2027-01-07T00:00:00-05:00'::timestamptz, NULL::timestamptz, 'https://thetrustees.org/program/south-shore-camps/', TRUE, 'From the camp''s site, checked 2026-12-22: "2027 Registration Begins Thursday, January 7, 2027 [portal https://trusteescampsouthshore.campbrainregistration.com/: ''Registration & Financial Assistance Applications for Summer 2027 will open in January.'']"; day only, no time given; The page loaded on 22 December and still says January 7, 2027. Re-read on the camp''s own page by a Claude session on 2026-12-22, not by a person; approved by Andrew by merging this; verified by Bunkcheck on 2026-12-22', now()
WHERE EXISTS (SELECT 1 FROM camps WHERE id = 'ab567b2b-2f35-5550-ad0b-c378b01b6ac4'::uuid)
  AND NOT EXISTS (SELECT 1 FROM registration_windows o WHERE o.camp_id = 'ab567b2b-2f35-5550-ad0b-c378b01b6ac4'::uuid
      AND o.session_id IS NULL AND o.id <> '90e1b000-9a08-568b-98d9-c4c955bb1fd5'::uuid
      AND o.opens_at >= '2026-07-01T00:00:00+00:00'::timestamptz AND o.opens_at < '2027-09-01T00:00:00+00:00'::timestamptz)
ON CONFLICT (id) DO UPDATE SET opens_at = EXCLUDED.opens_at, closes_at = EXCLUDED.closes_at,
  source_url = EXCLUDED.source_url, verified = EXCLUDED.verified, notes = EXCLUDED.notes, updated_at = now()
  WHERE registration_windows.notes IS NULL OR registration_windows.notes NOT LIKE 'From the owner%';

INSERT INTO registration_windows (id, camp_id, session_id, opens_at, closes_at, source_url, verified, notes, updated_at)
SELECT '642f4a7b-8c34-5c89-a5ae-4821d2b78f40'::uuid, 'dd049d21-b75a-53a4-ad57-4785c68d1b9c'::uuid, NULL, '2027-01-12T12:00:00-05:00'::timestamptz, NULL::timestamptz, 'https://www.tenacrecds.org/summer-programs', TRUE, 'From the camp''s site, checked 2026-12-22: "Return Family Enrollment Will Begin On Tuesday, January 5th at Noon! New Family Enrollment Will Begin on Tuesday, January 12th at Noon!"; date is for new families; earlier: returning families 2027-01-05 12:00; Year not printed. 2027 worked out from the weekdays: 5 Jan 2027 and 12 Jan 2027 are both Tuesdays (in 2026 they were Monday and Monday). Fairly confident, but the page itself never says 2027. Re-read on the camp''s own page by a Claude session on 2026-12-22, not by a person; approved by Andrew by merging this; verified by Bunkcheck on 2026-12-22', now()
WHERE EXISTS (SELECT 1 FROM camps WHERE id = 'dd049d21-b75a-53a4-ad57-4785c68d1b9c'::uuid)
  AND NOT EXISTS (SELECT 1 FROM registration_windows o WHERE o.camp_id = 'dd049d21-b75a-53a4-ad57-4785c68d1b9c'::uuid
      AND o.session_id IS NULL AND o.id <> '642f4a7b-8c34-5c89-a5ae-4821d2b78f40'::uuid
      AND o.opens_at >= '2026-07-01T00:00:00+00:00'::timestamptz AND o.opens_at < '2027-09-01T00:00:00+00:00'::timestamptz)
ON CONFLICT (id) DO UPDATE SET opens_at = EXCLUDED.opens_at, closes_at = EXCLUDED.closes_at,
  source_url = EXCLUDED.source_url, verified = EXCLUDED.verified, notes = EXCLUDED.notes, updated_at = now()
  WHERE registration_windows.notes IS NULL OR registration_windows.notes NOT LIKE 'From the owner%';

INSERT INTO registration_windows (id, camp_id, session_id, opens_at, closes_at, source_url, verified, notes, updated_at)
SELECT 'cc9b09f2-7f45-5364-a0a0-450f4cb2d67a'::uuid, 'd50d2807-3409-5ab8-bd69-96abf22ef22a'::uuid, NULL, '2027-01-13T09:00:00-05:00'::timestamptz, NULL::timestamptz, 'https://tastebudskitchen.com/east-greenwich/kids-cooking-camps/', TRUE, 'From the camp''s site, checked 2026-12-22: "2027 Summer Camp Registration will open January 13, 2027 at 9 AM!"; earlier: VIP list (no separate date given); Also: ''Taste Buds Kitchen Summer Camps will open for registration on January 13th for the 2027 season!''. Re-read on the camp''s own page by a Claude session on 2026-12-22, not by a person; approved by Andrew by merging this; verified by Bunkcheck on 2026-12-22', now()
WHERE EXISTS (SELECT 1 FROM camps WHERE id = 'd50d2807-3409-5ab8-bd69-96abf22ef22a'::uuid)
  AND NOT EXISTS (SELECT 1 FROM registration_windows o WHERE o.camp_id = 'd50d2807-3409-5ab8-bd69-96abf22ef22a'::uuid
      AND o.session_id IS NULL AND o.id <> 'cc9b09f2-7f45-5364-a0a0-450f4cb2d67a'::uuid
      AND o.opens_at >= '2026-07-01T00:00:00+00:00'::timestamptz AND o.opens_at < '2027-09-01T00:00:00+00:00'::timestamptz)
ON CONFLICT (id) DO UPDATE SET opens_at = EXCLUDED.opens_at, closes_at = EXCLUDED.closes_at,
  source_url = EXCLUDED.source_url, verified = EXCLUDED.verified, notes = EXCLUDED.notes, updated_at = now()
  WHERE registration_windows.notes IS NULL OR registration_windows.notes NOT LIKE 'From the owner%';

INSERT INTO registration_windows (id, camp_id, session_id, opens_at, closes_at, source_url, verified, notes, updated_at)
SELECT '9baa984e-479e-5317-9d5d-f23d05a14962'::uuid, '07e6c4da-dbf2-5b97-9c90-3e1cdd4fab8a'::uuid, NULL, '2027-01-15T00:00:00-05:00'::timestamptz, NULL::timestamptz, 'https://www.ppacri.org/outreach/next-stop-broadway', TRUE, 'From the camp''s site, checked 2026-12-22: "Registration for Summer 2027 opens January 15."; date is for everyone (Next Stop BROADWAY first come, first served; ENCORE! requires acceptance first); day only, no time given; Year and weekday not printed for January 15; 2027 inferred from ''Summer 2027''. No time given. The same sentence appears under both the Next Stop BROADWAY and ENCORE! sections. Re-read on the camp''s own page by a Claude session on 2026-12-22, not by a person; approved by Andrew by merging this; verified by Bunkcheck on 2026-12-22', now()
WHERE EXISTS (SELECT 1 FROM camps WHERE id = '07e6c4da-dbf2-5b97-9c90-3e1cdd4fab8a'::uuid)
  AND NOT EXISTS (SELECT 1 FROM registration_windows o WHERE o.camp_id = '07e6c4da-dbf2-5b97-9c90-3e1cdd4fab8a'::uuid
      AND o.session_id IS NULL AND o.id <> '9baa984e-479e-5317-9d5d-f23d05a14962'::uuid
      AND o.opens_at >= '2026-07-01T00:00:00+00:00'::timestamptz AND o.opens_at < '2027-09-01T00:00:00+00:00'::timestamptz)
ON CONFLICT (id) DO UPDATE SET opens_at = EXCLUDED.opens_at, closes_at = EXCLUDED.closes_at,
  source_url = EXCLUDED.source_url, verified = EXCLUDED.verified, notes = EXCLUDED.notes, updated_at = now()
  WHERE registration_windows.notes IS NULL OR registration_windows.notes NOT LIKE 'From the owner%';

INSERT INTO registration_windows (id, camp_id, session_id, opens_at, closes_at, source_url, verified, notes, updated_at)
SELECT '8cb65c3e-f80f-5914-a284-58cc77faa48b'::uuid, 'a25c277d-9e43-5e53-91fa-0fac8ffa8fd6'::uuid, NULL, '2027-01-20T12:00:00-05:00'::timestamptz, NULL::timestamptz, 'https://eliotschool.org/summer-program-for-children', TRUE, 'From the camp''s site, checked 2026-12-22: "Update on 11/30/2026: Registration for this program has been postponed to Wednesday, January 20, 2027 at 12:00 PM"; date is for everyone (first come, first served); Postponed by the camp on 30 November 2026 from Wednesday, January 13, 2027 at 12:00 PM (our 13 November read). Weekday matches. The page still carries the old line too: ''Registration for the 2026 Summer Program for Children opens at 12:00 PM Wednesday, January 13, 2027.''. Re-read on the camp''s own page by a Claude session on 2026-12-22, not by a person; approved by Andrew by merging this; verified by Bunkcheck on 2026-12-22', now()
WHERE EXISTS (SELECT 1 FROM camps WHERE id = 'a25c277d-9e43-5e53-91fa-0fac8ffa8fd6'::uuid)
  AND NOT EXISTS (SELECT 1 FROM registration_windows o WHERE o.camp_id = 'a25c277d-9e43-5e53-91fa-0fac8ffa8fd6'::uuid
      AND o.session_id IS NULL AND o.id <> '8cb65c3e-f80f-5914-a284-58cc77faa48b'::uuid
      AND o.opens_at >= '2026-07-01T00:00:00+00:00'::timestamptz AND o.opens_at < '2027-09-01T00:00:00+00:00'::timestamptz)
ON CONFLICT (id) DO UPDATE SET opens_at = EXCLUDED.opens_at, closes_at = EXCLUDED.closes_at,
  source_url = EXCLUDED.source_url, verified = EXCLUDED.verified, notes = EXCLUDED.notes, updated_at = now()
  WHERE registration_windows.notes IS NULL OR registration_windows.notes NOT LIKE 'From the owner%';

INSERT INTO registration_windows (id, camp_id, session_id, opens_at, closes_at, source_url, verified, notes, updated_at)
SELECT '18a763d7-3c14-5011-a58a-5fc24a09dea8'::uuid, 'abbb6054-82c6-566a-8f44-93ce34af9b9f'::uuid, NULL, '2027-01-22T09:00:00-05:00'::timestamptz, NULL::timestamptz, 'https://levitatecamps.com/registration/', TRUE, 'From the camp''s site, checked 2026-12-22: "2027 registration opens January 22 at 9AM."; Year and weekday not printed; 2027 inferred from ''2027 Registration''. Banner also says ''2027 Camp Registration January 22 9AM''. One registration page for all Levitate camps. Re-read on the camp''s own page by a Claude session on 2026-12-22, not by a person; approved by Andrew by merging this; verified by Bunkcheck on 2026-12-22', now()
WHERE EXISTS (SELECT 1 FROM camps WHERE id = 'abbb6054-82c6-566a-8f44-93ce34af9b9f'::uuid)
  AND NOT EXISTS (SELECT 1 FROM registration_windows o WHERE o.camp_id = 'abbb6054-82c6-566a-8f44-93ce34af9b9f'::uuid
      AND o.session_id IS NULL AND o.id <> '18a763d7-3c14-5011-a58a-5fc24a09dea8'::uuid
      AND o.opens_at >= '2026-07-01T00:00:00+00:00'::timestamptz AND o.opens_at < '2027-09-01T00:00:00+00:00'::timestamptz)
ON CONFLICT (id) DO UPDATE SET opens_at = EXCLUDED.opens_at, closes_at = EXCLUDED.closes_at,
  source_url = EXCLUDED.source_url, verified = EXCLUDED.verified, notes = EXCLUDED.notes, updated_at = now()
  WHERE registration_windows.notes IS NULL OR registration_windows.notes NOT LIKE 'From the owner%';

INSERT INTO registration_windows (id, camp_id, session_id, opens_at, closes_at, source_url, verified, notes, updated_at)
SELECT 'e66d35b6-58c0-5707-a9bb-1770c3c2a464'::uuid, 'a01a72be-64fe-5123-9d3b-f95d7f35ee73'::uuid, NULL, '2027-01-22T09:00:00-05:00'::timestamptz, NULL::timestamptz, 'https://levitatecamps.com/registration/', TRUE, 'From the camp''s site, checked 2026-12-22: "2027 registration opens January 22 at 9AM."; Year and weekday not printed; 2027 inferred from ''2027 Registration''. Banner also says ''2027 Camp Registration January 22 9AM''. One registration page for all Levitate camps. Re-read on the camp''s own page by a Claude session on 2026-12-22, not by a person; approved by Andrew by merging this; verified by Bunkcheck on 2026-12-22', now()
WHERE EXISTS (SELECT 1 FROM camps WHERE id = 'a01a72be-64fe-5123-9d3b-f95d7f35ee73'::uuid)
  AND NOT EXISTS (SELECT 1 FROM registration_windows o WHERE o.camp_id = 'a01a72be-64fe-5123-9d3b-f95d7f35ee73'::uuid
      AND o.session_id IS NULL AND o.id <> 'e66d35b6-58c0-5707-a9bb-1770c3c2a464'::uuid
      AND o.opens_at >= '2026-07-01T00:00:00+00:00'::timestamptz AND o.opens_at < '2027-09-01T00:00:00+00:00'::timestamptz)
ON CONFLICT (id) DO UPDATE SET opens_at = EXCLUDED.opens_at, closes_at = EXCLUDED.closes_at,
  source_url = EXCLUDED.source_url, verified = EXCLUDED.verified, notes = EXCLUDED.notes, updated_at = now()
  WHERE registration_windows.notes IS NULL OR registration_windows.notes NOT LIKE 'From the owner%';

INSERT INTO registration_windows (id, camp_id, session_id, opens_at, closes_at, source_url, verified, notes, updated_at)
SELECT '0a2610b3-115b-514c-8e21-247bd0fd1ec5'::uuid, '6fd7f9fd-a91d-5697-b2c5-eb7f92020522'::uuid, NULL, '2027-01-22T09:00:00-05:00'::timestamptz, NULL::timestamptz, 'https://levitatecamps.com/registration/', TRUE, 'From the camp''s site, checked 2026-12-22: "2027 registration opens January 22 at 9AM."; Year and weekday not printed; 2027 inferred from ''2027 Registration''. Banner also says ''2027 Camp Registration January 22 9AM''. One registration page for all Levitate camps. Re-read on the camp''s own page by a Claude session on 2026-12-22, not by a person; approved by Andrew by merging this; verified by Bunkcheck on 2026-12-22', now()
WHERE EXISTS (SELECT 1 FROM camps WHERE id = '6fd7f9fd-a91d-5697-b2c5-eb7f92020522'::uuid)
  AND NOT EXISTS (SELECT 1 FROM registration_windows o WHERE o.camp_id = '6fd7f9fd-a91d-5697-b2c5-eb7f92020522'::uuid
      AND o.session_id IS NULL AND o.id <> '0a2610b3-115b-514c-8e21-247bd0fd1ec5'::uuid
      AND o.opens_at >= '2026-07-01T00:00:00+00:00'::timestamptz AND o.opens_at < '2027-09-01T00:00:00+00:00'::timestamptz)
ON CONFLICT (id) DO UPDATE SET opens_at = EXCLUDED.opens_at, closes_at = EXCLUDED.closes_at,
  source_url = EXCLUDED.source_url, verified = EXCLUDED.verified, notes = EXCLUDED.notes, updated_at = now()
  WHERE registration_windows.notes IS NULL OR registration_windows.notes NOT LIKE 'From the owner%';

INSERT INTO registration_windows (id, camp_id, session_id, opens_at, closes_at, source_url, verified, notes, updated_at)
SELECT 'cbed88a2-6e5a-5f3b-b7d4-325eac25e4aa'::uuid, 'e1abc437-e472-51bd-a3a3-0591108be4d7'::uuid, NULL, '2027-02-01T00:00:00-05:00'::timestamptz, '2027-02-15T23:59:00-05:00'::timestamptz, 'https://courageoussailing.org/signup/', TRUE, 'From the camp''s site, checked 2026-12-22: "2027 Summer Youth Program lottery registration is open February 1st - 15th."; date is for lottery entries; day only, no time given; Important Dates list: ''Lottery Registration Opens: February 1 / Lottery Registration Closes: February 15 / Confirmation Letters emailed: March 1'' (no year). BUT the Steps To Lead section on the same page still says ''The lottery will open for registration from February 1-15, 2026.'' Looks like a stale line from last year; the 2027 date is inferred from the page''s 2027 heading. Worth flagging before an alert goes out. Lottery, so no advantage to registering early. Re-read on the camp''s own page by a Claude session on 2026-12-22, not by a person; approved by Andrew by merging this; verified by Bunkcheck on 2026-12-22', now()
WHERE EXISTS (SELECT 1 FROM camps WHERE id = 'e1abc437-e472-51bd-a3a3-0591108be4d7'::uuid)
  AND NOT EXISTS (SELECT 1 FROM registration_windows o WHERE o.camp_id = 'e1abc437-e472-51bd-a3a3-0591108be4d7'::uuid
      AND o.session_id IS NULL AND o.id <> 'cbed88a2-6e5a-5f3b-b7d4-325eac25e4aa'::uuid
      AND o.opens_at >= '2026-07-01T00:00:00+00:00'::timestamptz AND o.opens_at < '2027-09-01T00:00:00+00:00'::timestamptz)
ON CONFLICT (id) DO UPDATE SET opens_at = EXCLUDED.opens_at, closes_at = EXCLUDED.closes_at,
  source_url = EXCLUDED.source_url, verified = EXCLUDED.verified, notes = EXCLUDED.notes, updated_at = now()
  WHERE registration_windows.notes IS NULL OR registration_windows.notes NOT LIKE 'From the owner%';

INSERT INTO registration_windows (id, camp_id, session_id, opens_at, closes_at, source_url, verified, notes, updated_at)
SELECT '706bb0ab-c286-576e-9e09-13c76fa5523b'::uuid, 'f2466b0d-2e8a-54c1-afb8-024fd18ee608'::uuid, NULL, '2027-02-01T00:00:00-05:00'::timestamptz, NULL::timestamptz, 'https://edgewoodsailing.org/youth/registration/closed', TRUE, 'From the camp''s site, checked 2026-12-22: "Registrations for the 2027 season will open on February 1."; day only, no time given; Also: ''Youth registrations are closed for 2026. Registrations for the 2027 season will open on February 1.'' Weekday not printed. The direct fetch of this URL came back nearly empty once; it loaded fine via the site''s own Register link (edgewoodsailing.org/node/add/youth-registration redirects here). Re-read on the camp''s own page by a Claude session on 2026-12-22, not by a person; approved by Andrew by merging this; verified by Bunkcheck on 2026-12-22', now()
WHERE EXISTS (SELECT 1 FROM camps WHERE id = 'f2466b0d-2e8a-54c1-afb8-024fd18ee608'::uuid)
  AND NOT EXISTS (SELECT 1 FROM registration_windows o WHERE o.camp_id = 'f2466b0d-2e8a-54c1-afb8-024fd18ee608'::uuid
      AND o.session_id IS NULL AND o.id <> '706bb0ab-c286-576e-9e09-13c76fa5523b'::uuid
      AND o.opens_at >= '2026-07-01T00:00:00+00:00'::timestamptz AND o.opens_at < '2027-09-01T00:00:00+00:00'::timestamptz)
ON CONFLICT (id) DO UPDATE SET opens_at = EXCLUDED.opens_at, closes_at = EXCLUDED.closes_at,
  source_url = EXCLUDED.source_url, verified = EXCLUDED.verified, notes = EXCLUDED.notes, updated_at = now()
  WHERE registration_windows.notes IS NULL OR registration_windows.notes NOT LIKE 'From the owner%';

INSERT INTO registration_windows (id, camp_id, session_id, opens_at, closes_at, source_url, verified, notes, updated_at)
SELECT '5f921f15-1f9d-5aed-9e09-71aae6b50002'::uuid, 'b56c2654-95ae-54a3-8faf-8021ec0bb480'::uuid, NULL, '2027-02-02T09:00:00-05:00'::timestamptz, NULL::timestamptz, 'https://savebay.org/baycamps/', TRUE, 'From the camp''s site, checked 2026-12-22: "BayCamp registration opens on Tuesday, February 2, 2027 at 9:00am"; Scholarship applications close January 20, 2027. Re-read on the camp''s own page by a Claude session on 2026-12-22, not by a person; approved by Andrew by merging this; verified by Bunkcheck on 2026-12-22', now()
WHERE EXISTS (SELECT 1 FROM camps WHERE id = 'b56c2654-95ae-54a3-8faf-8021ec0bb480'::uuid)
  AND NOT EXISTS (SELECT 1 FROM registration_windows o WHERE o.camp_id = 'b56c2654-95ae-54a3-8faf-8021ec0bb480'::uuid
      AND o.session_id IS NULL AND o.id <> '5f921f15-1f9d-5aed-9e09-71aae6b50002'::uuid
      AND o.opens_at >= '2026-07-01T00:00:00+00:00'::timestamptz AND o.opens_at < '2027-09-01T00:00:00+00:00'::timestamptz)
ON CONFLICT (id) DO UPDATE SET opens_at = EXCLUDED.opens_at, closes_at = EXCLUDED.closes_at,
  source_url = EXCLUDED.source_url, verified = EXCLUDED.verified, notes = EXCLUDED.notes, updated_at = now()
  WHERE registration_windows.notes IS NULL OR registration_windows.notes NOT LIKE 'From the owner%';

INSERT INTO registration_windows (id, camp_id, session_id, opens_at, closes_at, source_url, verified, notes, updated_at)
SELECT '458d13a6-e307-5a16-83ab-afc16b6d3cdd'::uuid, '8d44c93c-d39b-5398-8736-210ece4b411a'::uuid, NULL, '2027-03-01T00:00:00-05:00'::timestamptz, NULL::timestamptz, 'https://peopleincfr.org/wp-content/uploads/Camp-Jack-Brochure-2-1.pdf', FALSE, 'From the camp''s site, checked 2026-12-22: "Every year, registration for Camp Jack begins on March 1st. Registration is on a first come first serve basis."; date is for everyone (first come, first served; campers with Type 1 diabetes, their siblings or relatives, and close friends); day only, no time given; Recurring rule, not a 2027-specific date; the brochure lists ''2025 theme weeks'', so it is an older brochure. March 1, 2027 is an inference from ''every year''', now()
WHERE EXISTS (SELECT 1 FROM camps WHERE id = '8d44c93c-d39b-5398-8736-210ece4b411a'::uuid)
  AND NOT EXISTS (SELECT 1 FROM registration_windows o WHERE o.camp_id = '8d44c93c-d39b-5398-8736-210ece4b411a'::uuid
      AND o.session_id IS NULL AND o.id <> '458d13a6-e307-5a16-83ab-afc16b6d3cdd'::uuid
      AND o.opens_at >= '2026-07-01T00:00:00+00:00'::timestamptz AND o.opens_at < '2027-09-01T00:00:00+00:00'::timestamptz)
ON CONFLICT (id) DO UPDATE SET opens_at = EXCLUDED.opens_at, closes_at = EXCLUDED.closes_at,
  source_url = EXCLUDED.source_url, verified = EXCLUDED.verified, notes = EXCLUDED.notes, updated_at = now()
  WHERE registration_windows.notes IS NULL OR registration_windows.notes NOT LIKE 'From the owner%';

INSERT INTO registration_windows (id, camp_id, session_id, opens_at, closes_at, source_url, verified, notes, updated_at)
SELECT '05d4e3ef-c3b5-54ef-a467-5c97e341b1c4'::uuid, '8d83f5c5-cb9c-5156-870a-ad59821c8a40'::uuid, NULL, '2027-03-01T00:00:00-05:00'::timestamptz, NULL::timestamptz, 'https://franklinma.gov/1158/Summer-Camp', TRUE, 'From the camp''s site, checked 2026-12-22: "2027 Summer Camp We will begin registration on March 1, 2027"; day only, no time given; No time given. Re-read on the camp''s own page by a Claude session on 2026-12-22, not by a person; approved by Andrew by merging this; verified by Bunkcheck on 2026-12-22', now()
WHERE EXISTS (SELECT 1 FROM camps WHERE id = '8d83f5c5-cb9c-5156-870a-ad59821c8a40'::uuid)
  AND NOT EXISTS (SELECT 1 FROM registration_windows o WHERE o.camp_id = '8d83f5c5-cb9c-5156-870a-ad59821c8a40'::uuid
      AND o.session_id IS NULL AND o.id <> '05d4e3ef-c3b5-54ef-a467-5c97e341b1c4'::uuid
      AND o.opens_at >= '2026-07-01T00:00:00+00:00'::timestamptz AND o.opens_at < '2027-09-01T00:00:00+00:00'::timestamptz)
ON CONFLICT (id) DO UPDATE SET opens_at = EXCLUDED.opens_at, closes_at = EXCLUDED.closes_at,
  source_url = EXCLUDED.source_url, verified = EXCLUDED.verified, notes = EXCLUDED.notes, updated_at = now()
  WHERE registration_windows.notes IS NULL OR registration_windows.notes NOT LIKE 'From the owner%';

INSERT INTO registration_windows (id, camp_id, session_id, opens_at, closes_at, source_url, verified, notes, updated_at)
SELECT '80ec7955-2355-591f-9b74-8d16f9c3bfd2'::uuid, 'dbad0945-079d-5ff2-b228-137cc644a6ac'::uuid, NULL, '2027-03-01T00:00:00-05:00'::timestamptz, NULL::timestamptz, 'https://artsaliveri.org/summer-camp-performing-arts/', TRUE, 'From the camp''s site, checked 2026-12-22: "2027 Summer Camp Registration Opens March 1, 2027"; day only, no time given; Re-read on the camp''s own page by a Claude session on 2026-12-22, not by a person; approved by Andrew by merging this; verified by Bunkcheck on 2026-12-22', now()
WHERE EXISTS (SELECT 1 FROM camps WHERE id = 'dbad0945-079d-5ff2-b228-137cc644a6ac'::uuid)
  AND NOT EXISTS (SELECT 1 FROM registration_windows o WHERE o.camp_id = 'dbad0945-079d-5ff2-b228-137cc644a6ac'::uuid
      AND o.session_id IS NULL AND o.id <> '80ec7955-2355-591f-9b74-8d16f9c3bfd2'::uuid
      AND o.opens_at >= '2026-07-01T00:00:00+00:00'::timestamptz AND o.opens_at < '2027-09-01T00:00:00+00:00'::timestamptz)
ON CONFLICT (id) DO UPDATE SET opens_at = EXCLUDED.opens_at, closes_at = EXCLUDED.closes_at,
  source_url = EXCLUDED.source_url, verified = EXCLUDED.verified, notes = EXCLUDED.notes, updated_at = now()
  WHERE registration_windows.notes IS NULL OR registration_windows.notes NOT LIKE 'From the owner%';

INSERT INTO registration_windows (id, camp_id, session_id, opens_at, closes_at, source_url, verified, notes, updated_at)
SELECT 'dbacbcc0-0dac-5a67-a6df-02f6f600e2a4'::uuid, '6ca06b28-fa3d-5b4a-ab08-4c3f7fc48df6'::uuid, NULL, '2027-04-05T00:00:00-04:00'::timestamptz, NULL::timestamptz, 'https://www.watupparowingcenter.org/summer-rowing', TRUE, 'From the camp''s site, checked 2026-12-22: "Registration for summer 2027 opens April 5, 2027!"; day only, no time given; No time given. Re-read on the camp''s own page by a Claude session on 2026-12-22, not by a person; approved by Andrew by merging this; verified by Bunkcheck on 2026-12-22', now()
WHERE EXISTS (SELECT 1 FROM camps WHERE id = '6ca06b28-fa3d-5b4a-ab08-4c3f7fc48df6'::uuid)
  AND NOT EXISTS (SELECT 1 FROM registration_windows o WHERE o.camp_id = '6ca06b28-fa3d-5b4a-ab08-4c3f7fc48df6'::uuid
      AND o.session_id IS NULL AND o.id <> 'dbacbcc0-0dac-5a67-a6df-02f6f600e2a4'::uuid
      AND o.opens_at >= '2026-07-01T00:00:00+00:00'::timestamptz AND o.opens_at < '2027-09-01T00:00:00+00:00'::timestamptz)
ON CONFLICT (id) DO UPDATE SET opens_at = EXCLUDED.opens_at, closes_at = EXCLUDED.closes_at,
  source_url = EXCLUDED.source_url, verified = EXCLUDED.verified, notes = EXCLUDED.notes, updated_at = now()
  WHERE registration_windows.notes IS NULL OR registration_windows.notes NOT LIKE 'From the owner%';

INSERT INTO registration_windows (id, camp_id, session_id, opens_at, closes_at, source_url, verified, notes, updated_at)
SELECT 'b3e1664d-f2e4-578b-9507-dac9c033050a'::uuid, '8c9436f1-2b47-5b05-a5e4-5ba86dab8fe4'::uuid, NULL, '2026-12-01T12:00:00-05:00'::timestamptz, NULL::timestamptz, 'https://www.community-boating.org/junior/welcome/', TRUE, 'From the camp''s site, checked 2026-12-30: "2027 Registration: Opens December 1st, 2026 at 12:00 pm EST"; Already open. Re-read on the camp''s own page by a Claude session on 2026-12-30, not by a person; approved by Andrew by merging this; verified by Bunkcheck on 2026-12-30', now()
WHERE EXISTS (SELECT 1 FROM camps WHERE id = '8c9436f1-2b47-5b05-a5e4-5ba86dab8fe4'::uuid)
  AND NOT EXISTS (SELECT 1 FROM registration_windows o WHERE o.camp_id = '8c9436f1-2b47-5b05-a5e4-5ba86dab8fe4'::uuid
      AND o.session_id IS NULL AND o.id <> 'b3e1664d-f2e4-578b-9507-dac9c033050a'::uuid
      AND o.opens_at >= '2026-07-01T00:00:00+00:00'::timestamptz AND o.opens_at < '2027-09-01T00:00:00+00:00'::timestamptz)
ON CONFLICT (id) DO UPDATE SET opens_at = EXCLUDED.opens_at, closes_at = EXCLUDED.closes_at,
  source_url = EXCLUDED.source_url, verified = EXCLUDED.verified, notes = EXCLUDED.notes, updated_at = now()
  WHERE registration_windows.notes IS NULL OR registration_windows.notes NOT LIKE 'From the owner%';

INSERT INTO registration_windows (id, camp_id, session_id, opens_at, closes_at, source_url, verified, notes, updated_at)
SELECT '0ae8eee7-9c88-5e97-ae27-d6b47b9445cf'::uuid, '5c883204-d235-508e-9f8b-173985b6f3e8'::uuid, NULL, '2026-12-07T00:00:00-05:00'::timestamptz, NULL::timestamptz, 'https://www.bchigh.edu/summer-camps', TRUE, 'From the camp''s site, checked 2026-12-30: "Registration for Summer 2027 will open on December 7th, and we look forward to having your child with us next summer!"; day only, no time given; Day only, no time given. Year not printed; December 7, 2026 is the next one for Summer 2027, so it is already open. Re-read on the camp''s own page by a Claude session on 2026-12-30, not by a person; approved by Andrew by merging this; verified by Bunkcheck on 2026-12-30', now()
WHERE EXISTS (SELECT 1 FROM camps WHERE id = '5c883204-d235-508e-9f8b-173985b6f3e8'::uuid)
  AND NOT EXISTS (SELECT 1 FROM registration_windows o WHERE o.camp_id = '5c883204-d235-508e-9f8b-173985b6f3e8'::uuid
      AND o.session_id IS NULL AND o.id <> '0ae8eee7-9c88-5e97-ae27-d6b47b9445cf'::uuid
      AND o.opens_at >= '2026-07-01T00:00:00+00:00'::timestamptz AND o.opens_at < '2027-09-01T00:00:00+00:00'::timestamptz)
ON CONFLICT (id) DO UPDATE SET opens_at = EXCLUDED.opens_at, closes_at = EXCLUDED.closes_at,
  source_url = EXCLUDED.source_url, verified = EXCLUDED.verified, notes = EXCLUDED.notes, updated_at = now()
  WHERE registration_windows.notes IS NULL OR registration_windows.notes NOT LIKE 'From the owner%';

INSERT INTO registration_windows (id, camp_id, session_id, opens_at, closes_at, source_url, verified, notes, updated_at)
SELECT '15584f7f-ef92-51b2-ab82-28160467c047'::uuid, 'a9925037-92dc-530c-838a-460a408ec5ba'::uuid, NULL, '2026-12-08T09:00:00-05:00'::timestamptz, NULL::timestamptz, 'https://bvrcamp.org/', TRUE, 'From the camp''s site, checked 2026-12-30: "New Families: Register on December 8 at 9:00am."; date is for new families; Year not printed; December 8, 2026, already open. Re-read on the camp''s own page by a Claude session on 2026-12-30, not by a person; approved by Andrew by merging this; verified by Bunkcheck on 2026-12-30', now()
WHERE EXISTS (SELECT 1 FROM camps WHERE id = 'a9925037-92dc-530c-838a-460a408ec5ba'::uuid)
  AND NOT EXISTS (SELECT 1 FROM registration_windows o WHERE o.camp_id = 'a9925037-92dc-530c-838a-460a408ec5ba'::uuid
      AND o.session_id IS NULL AND o.id <> '15584f7f-ef92-51b2-ab82-28160467c047'::uuid
      AND o.opens_at >= '2026-07-01T00:00:00+00:00'::timestamptz AND o.opens_at < '2027-09-01T00:00:00+00:00'::timestamptz)
ON CONFLICT (id) DO UPDATE SET opens_at = EXCLUDED.opens_at, closes_at = EXCLUDED.closes_at,
  source_url = EXCLUDED.source_url, verified = EXCLUDED.verified, notes = EXCLUDED.notes, updated_at = now()
  WHERE registration_windows.notes IS NULL OR registration_windows.notes NOT LIKE 'From the owner%';

INSERT INTO registration_windows (id, camp_id, session_id, opens_at, closes_at, source_url, verified, notes, updated_at)
SELECT '9866a84f-c273-5c07-a512-19a96fb2cf4f'::uuid, 'a807f5fb-17b8-5603-88a1-62209d18d4bf'::uuid, NULL, '2026-12-09T12:00:00-05:00'::timestamptz, NULL::timestamptz, 'https://bbnsummer.com/registered-families/register/', TRUE, 'From the camp''s site, checked 2026-12-30: "Registration for Summer 2027 is opening December 9th at noon!"; Year not printed; December 9, 2026, already open. Re-read on the camp''s own page by a Claude session on 2026-12-30, not by a person; approved by Andrew by merging this; verified by Bunkcheck on 2026-12-30', now()
WHERE EXISTS (SELECT 1 FROM camps WHERE id = 'a807f5fb-17b8-5603-88a1-62209d18d4bf'::uuid)
  AND NOT EXISTS (SELECT 1 FROM registration_windows o WHERE o.camp_id = 'a807f5fb-17b8-5603-88a1-62209d18d4bf'::uuid
      AND o.session_id IS NULL AND o.id <> '9866a84f-c273-5c07-a512-19a96fb2cf4f'::uuid
      AND o.opens_at >= '2026-07-01T00:00:00+00:00'::timestamptz AND o.opens_at < '2027-09-01T00:00:00+00:00'::timestamptz)
ON CONFLICT (id) DO UPDATE SET opens_at = EXCLUDED.opens_at, closes_at = EXCLUDED.closes_at,
  source_url = EXCLUDED.source_url, verified = EXCLUDED.verified, notes = EXCLUDED.notes, updated_at = now()
  WHERE registration_windows.notes IS NULL OR registration_windows.notes NOT LIKE 'From the owner%';

INSERT INTO registration_windows (id, camp_id, session_id, opens_at, closes_at, source_url, verified, notes, updated_at)
SELECT '2c13e2c6-c2cc-57e0-9e66-ad8dcff9f4b8'::uuid, '7184e501-b1db-50bc-933a-892eb7147c6d'::uuid, NULL, '2027-01-01T00:00:00-05:00'::timestamptz, NULL::timestamptz, 'https://www.codeandcircuit.org/summer', TRUE, 'From the camp''s site, checked 2026-12-30: "Registration Opens Jan. 1"; day only, no time given; Day only, no time given. Year not printed; on the summer page, so January 1, 2027. Re-read on the camp''s own page by a Claude session on 2026-12-30, not by a person; approved by Andrew by merging this; verified by Bunkcheck on 2026-12-30', now()
WHERE EXISTS (SELECT 1 FROM camps WHERE id = '7184e501-b1db-50bc-933a-892eb7147c6d'::uuid)
  AND NOT EXISTS (SELECT 1 FROM registration_windows o WHERE o.camp_id = '7184e501-b1db-50bc-933a-892eb7147c6d'::uuid
      AND o.session_id IS NULL AND o.id <> '2c13e2c6-c2cc-57e0-9e66-ad8dcff9f4b8'::uuid
      AND o.opens_at >= '2026-07-01T00:00:00+00:00'::timestamptz AND o.opens_at < '2027-09-01T00:00:00+00:00'::timestamptz)
ON CONFLICT (id) DO UPDATE SET opens_at = EXCLUDED.opens_at, closes_at = EXCLUDED.closes_at,
  source_url = EXCLUDED.source_url, verified = EXCLUDED.verified, notes = EXCLUDED.notes, updated_at = now()
  WHERE registration_windows.notes IS NULL OR registration_windows.notes NOT LIKE 'From the owner%';

INSERT INTO registration_windows (id, camp_id, session_id, opens_at, closes_at, source_url, verified, notes, updated_at)
SELECT '2baaba74-83b3-5e50-b301-71d96d782eea'::uuid, 'd69af9f3-98d2-53ab-91de-41c3fc13e137'::uuid, NULL, '2027-01-01T00:00:00-05:00'::timestamptz, NULL::timestamptz, 'https://www.ultracamp.com/info/upcomingsessions.aspx?idCamp=511&campCode=bib&idLocation=1878', TRUE, 'From the camp''s site, checked 2026-12-30: "Registration opens on January 1st."; day only, no time given; Day only, no time given. Year not printed; on the camp''s sessions page for summer 2027, so January 1, 2027. Re-read on the camp''s own page by a Claude session on 2026-12-30, not by a person; approved by Andrew by merging this; verified by Bunkcheck on 2026-12-30', now()
WHERE EXISTS (SELECT 1 FROM camps WHERE id = 'd69af9f3-98d2-53ab-91de-41c3fc13e137'::uuid)
  AND NOT EXISTS (SELECT 1 FROM registration_windows o WHERE o.camp_id = 'd69af9f3-98d2-53ab-91de-41c3fc13e137'::uuid
      AND o.session_id IS NULL AND o.id <> '2baaba74-83b3-5e50-b301-71d96d782eea'::uuid
      AND o.opens_at >= '2026-07-01T00:00:00+00:00'::timestamptz AND o.opens_at < '2027-09-01T00:00:00+00:00'::timestamptz)
ON CONFLICT (id) DO UPDATE SET opens_at = EXCLUDED.opens_at, closes_at = EXCLUDED.closes_at,
  source_url = EXCLUDED.source_url, verified = EXCLUDED.verified, notes = EXCLUDED.notes, updated_at = now()
  WHERE registration_windows.notes IS NULL OR registration_windows.notes NOT LIKE 'From the owner%';

INSERT INTO registration_windows (id, camp_id, session_id, opens_at, closes_at, source_url, verified, notes, updated_at)
SELECT '5c3a4785-7a06-59e3-8268-a249b8a0621c'::uuid, '4ee6410e-6025-5264-9cf7-1d66a57b534b'::uuid, NULL, '2027-01-04T10:00:00-05:00'::timestamptz, NULL::timestamptz, 'https://www.eshcircusarts.com/youth-summer-program/', TRUE, 'From the camp''s site, checked 2026-12-30: "Registration opens Monday January 4th, 2027, at 10am!"; Weekday matches. Re-read on the camp''s own page by a Claude session on 2026-12-30, not by a person; approved by Andrew by merging this; verified by Bunkcheck on 2026-12-30', now()
WHERE EXISTS (SELECT 1 FROM camps WHERE id = '4ee6410e-6025-5264-9cf7-1d66a57b534b'::uuid)
  AND NOT EXISTS (SELECT 1 FROM registration_windows o WHERE o.camp_id = '4ee6410e-6025-5264-9cf7-1d66a57b534b'::uuid
      AND o.session_id IS NULL AND o.id <> '5c3a4785-7a06-59e3-8268-a249b8a0621c'::uuid
      AND o.opens_at >= '2026-07-01T00:00:00+00:00'::timestamptz AND o.opens_at < '2027-09-01T00:00:00+00:00'::timestamptz)
ON CONFLICT (id) DO UPDATE SET opens_at = EXCLUDED.opens_at, closes_at = EXCLUDED.closes_at,
  source_url = EXCLUDED.source_url, verified = EXCLUDED.verified, notes = EXCLUDED.notes, updated_at = now()
  WHERE registration_windows.notes IS NULL OR registration_windows.notes NOT LIKE 'From the owner%';

INSERT INTO registration_windows (id, camp_id, session_id, opens_at, closes_at, source_url, verified, notes, updated_at)
SELECT 'b4bc922e-5513-5d1a-bedd-c53b8f1abf9e'::uuid, '087bf7f9-b5df-591f-8270-ec6e6e089c17'::uuid, NULL, '2027-01-13T09:00:00-05:00'::timestamptz, NULL::timestamptz, 'https://www.summerfenn.org', TRUE, 'From the camp''s site, checked 2026-12-30: "Wednesday, January 13th, 9am"; date is for new families; earlier: priority registration and a sibling day for returning 2026 families come first; Under ''2027 Registration Dates''; general registration. Weekday matches January 13, 2027. Re-read on the camp''s own page by a Claude session on 2026-12-30, not by a person; approved by Andrew by merging this; verified by Bunkcheck on 2026-12-30', now()
WHERE EXISTS (SELECT 1 FROM camps WHERE id = '087bf7f9-b5df-591f-8270-ec6e6e089c17'::uuid)
  AND NOT EXISTS (SELECT 1 FROM registration_windows o WHERE o.camp_id = '087bf7f9-b5df-591f-8270-ec6e6e089c17'::uuid
      AND o.session_id IS NULL AND o.id <> 'b4bc922e-5513-5d1a-bedd-c53b8f1abf9e'::uuid
      AND o.opens_at >= '2026-07-01T00:00:00+00:00'::timestamptz AND o.opens_at < '2027-09-01T00:00:00+00:00'::timestamptz)
ON CONFLICT (id) DO UPDATE SET opens_at = EXCLUDED.opens_at, closes_at = EXCLUDED.closes_at,
  source_url = EXCLUDED.source_url, verified = EXCLUDED.verified, notes = EXCLUDED.notes, updated_at = now()
  WHERE registration_windows.notes IS NULL OR registration_windows.notes NOT LIKE 'From the owner%';

INSERT INTO registration_windows (id, camp_id, session_id, opens_at, closes_at, source_url, verified, notes, updated_at)
SELECT '3ea15f73-2259-5813-b925-6b3d50f27014'::uuid, 'cc0cd287-48e2-55ba-9589-3ac60b02761a'::uuid, NULL, '2027-01-13T06:00:00-05:00'::timestamptz, NULL::timestamptz, 'https://www.massaudubon.org/places-to-explore/wildlife-sanctuaries/moose-hill/camp', TRUE, 'From the camp''s site, checked 2026-12-30: "Online registration opens January 13, 2027, at 6:00 am."; earlier: Mass Audubon members: Early Bird registration in December; Re-read on the camp''s own page by a Claude session on 2026-12-30, not by a person; approved by Andrew by merging this; verified by Bunkcheck on 2026-12-30', now()
WHERE EXISTS (SELECT 1 FROM camps WHERE id = 'cc0cd287-48e2-55ba-9589-3ac60b02761a'::uuid)
  AND NOT EXISTS (SELECT 1 FROM registration_windows o WHERE o.camp_id = 'cc0cd287-48e2-55ba-9589-3ac60b02761a'::uuid
      AND o.session_id IS NULL AND o.id <> '3ea15f73-2259-5813-b925-6b3d50f27014'::uuid
      AND o.opens_at >= '2026-07-01T00:00:00+00:00'::timestamptz AND o.opens_at < '2027-09-01T00:00:00+00:00'::timestamptz)
ON CONFLICT (id) DO UPDATE SET opens_at = EXCLUDED.opens_at, closes_at = EXCLUDED.closes_at,
  source_url = EXCLUDED.source_url, verified = EXCLUDED.verified, notes = EXCLUDED.notes, updated_at = now()
  WHERE registration_windows.notes IS NULL OR registration_windows.notes NOT LIKE 'From the owner%';

INSERT INTO registration_windows (id, camp_id, session_id, opens_at, closes_at, source_url, verified, notes, updated_at)
SELECT 'f25e47fe-51c9-572d-8fb1-2afcf5311a50'::uuid, 'cbe6ce08-60d9-5465-a654-33876ed52d30'::uuid, NULL, '2027-01-13T06:00:00-05:00'::timestamptz, NULL::timestamptz, 'https://www.massaudubon.org/places-to-explore/wildlife-sanctuaries/broadmoor/camp', TRUE, 'From the camp''s site, checked 2026-12-30: "Online registration opens January 13, 2027, at 6:00 am."; earlier: Mass Audubon members: Early Bird registration December 7 to 18, 2026; The page said January 14, 2026 on 7 December; it now says January 13, 2027. Re-read on the camp''s own page by a Claude session on 2026-12-30, not by a person; approved by Andrew by merging this; verified by Bunkcheck on 2026-12-30', now()
WHERE EXISTS (SELECT 1 FROM camps WHERE id = 'cbe6ce08-60d9-5465-a654-33876ed52d30'::uuid)
  AND NOT EXISTS (SELECT 1 FROM registration_windows o WHERE o.camp_id = 'cbe6ce08-60d9-5465-a654-33876ed52d30'::uuid
      AND o.session_id IS NULL AND o.id <> 'f25e47fe-51c9-572d-8fb1-2afcf5311a50'::uuid
      AND o.opens_at >= '2026-07-01T00:00:00+00:00'::timestamptz AND o.opens_at < '2027-09-01T00:00:00+00:00'::timestamptz)
ON CONFLICT (id) DO UPDATE SET opens_at = EXCLUDED.opens_at, closes_at = EXCLUDED.closes_at,
  source_url = EXCLUDED.source_url, verified = EXCLUDED.verified, notes = EXCLUDED.notes, updated_at = now()
  WHERE registration_windows.notes IS NULL OR registration_windows.notes NOT LIKE 'From the owner%';

INSERT INTO registration_windows (id, camp_id, session_id, opens_at, closes_at, source_url, verified, notes, updated_at)
SELECT '4135d3da-9156-5878-a725-b9ab945b03f8'::uuid, 'df284307-8ab0-591b-ab86-76eab8f46ed2'::uuid, NULL, '2027-01-20T06:00:00-05:00'::timestamptz, NULL::timestamptz, 'https://www.massaudubon.org/places-to-explore/wildlife-sanctuaries/stony-brook/camp', TRUE, 'From the camp''s site, checked 2026-12-30: "Online registration opens January 20, 2027, at 6:00 am."; earlier: Mass Audubon members: Early Bird registration in December; Re-read on the camp''s own page by a Claude session on 2026-12-30, not by a person; approved by Andrew by merging this; verified by Bunkcheck on 2026-12-30', now()
WHERE EXISTS (SELECT 1 FROM camps WHERE id = 'df284307-8ab0-591b-ab86-76eab8f46ed2'::uuid)
  AND NOT EXISTS (SELECT 1 FROM registration_windows o WHERE o.camp_id = 'df284307-8ab0-591b-ab86-76eab8f46ed2'::uuid
      AND o.session_id IS NULL AND o.id <> '4135d3da-9156-5878-a725-b9ab945b03f8'::uuid
      AND o.opens_at >= '2026-07-01T00:00:00+00:00'::timestamptz AND o.opens_at < '2027-09-01T00:00:00+00:00'::timestamptz)
ON CONFLICT (id) DO UPDATE SET opens_at = EXCLUDED.opens_at, closes_at = EXCLUDED.closes_at,
  source_url = EXCLUDED.source_url, verified = EXCLUDED.verified, notes = EXCLUDED.notes, updated_at = now()
  WHERE registration_windows.notes IS NULL OR registration_windows.notes NOT LIKE 'From the owner%';

INSERT INTO registration_windows (id, camp_id, session_id, opens_at, closes_at, source_url, verified, notes, updated_at)
SELECT '6b9b6131-3ebe-5662-ab8e-be2adeb78811'::uuid, '85df681b-a9f4-5e6c-a82f-da48383c4ee8'::uuid, NULL, '2027-01-20T06:00:00-05:00'::timestamptz, NULL::timestamptz, 'https://www.massaudubon.org/places-to-explore/wildlife-sanctuaries/habitat/camp', TRUE, 'From the camp''s site, checked 2026-12-30: "Online registration opens January 20, 2027, at 6:00 am."; earlier: Mass Audubon members: Early Bird registration in December; Re-read on the camp''s own page by a Claude session on 2026-12-30, not by a person; approved by Andrew by merging this; verified by Bunkcheck on 2026-12-30', now()
WHERE EXISTS (SELECT 1 FROM camps WHERE id = '85df681b-a9f4-5e6c-a82f-da48383c4ee8'::uuid)
  AND NOT EXISTS (SELECT 1 FROM registration_windows o WHERE o.camp_id = '85df681b-a9f4-5e6c-a82f-da48383c4ee8'::uuid
      AND o.session_id IS NULL AND o.id <> '6b9b6131-3ebe-5662-ab8e-be2adeb78811'::uuid
      AND o.opens_at >= '2026-07-01T00:00:00+00:00'::timestamptz AND o.opens_at < '2027-09-01T00:00:00+00:00'::timestamptz)
ON CONFLICT (id) DO UPDATE SET opens_at = EXCLUDED.opens_at, closes_at = EXCLUDED.closes_at,
  source_url = EXCLUDED.source_url, verified = EXCLUDED.verified, notes = EXCLUDED.notes, updated_at = now()
  WHERE registration_windows.notes IS NULL OR registration_windows.notes NOT LIKE 'From the owner%';

INSERT INTO registration_windows (id, camp_id, session_id, opens_at, closes_at, source_url, verified, notes, updated_at)
SELECT 'e001ca77-07d0-5018-a990-a2038d7d8e49'::uuid, '906e5783-eb41-5a60-984d-21ce5b5590f7'::uuid, NULL, '2027-01-27T06:00:00-05:00'::timestamptz, NULL::timestamptz, 'https://www.massaudubon.org/places-to-explore/wildlife-sanctuaries/drumlin-farm/camp', TRUE, 'From the camp''s site, checked 2026-12-30: "Online registration opens January 27, 2027, at 6:00 am."; earlier: Mass Audubon members: Early Bird registration in December; Re-read on the camp''s own page by a Claude session on 2026-12-30, not by a person; approved by Andrew by merging this; verified by Bunkcheck on 2026-12-30', now()
WHERE EXISTS (SELECT 1 FROM camps WHERE id = '906e5783-eb41-5a60-984d-21ce5b5590f7'::uuid)
  AND NOT EXISTS (SELECT 1 FROM registration_windows o WHERE o.camp_id = '906e5783-eb41-5a60-984d-21ce5b5590f7'::uuid
      AND o.session_id IS NULL AND o.id <> 'e001ca77-07d0-5018-a990-a2038d7d8e49'::uuid
      AND o.opens_at >= '2026-07-01T00:00:00+00:00'::timestamptz AND o.opens_at < '2027-09-01T00:00:00+00:00'::timestamptz)
ON CONFLICT (id) DO UPDATE SET opens_at = EXCLUDED.opens_at, closes_at = EXCLUDED.closes_at,
  source_url = EXCLUDED.source_url, verified = EXCLUDED.verified, notes = EXCLUDED.notes, updated_at = now()
  WHERE registration_windows.notes IS NULL OR registration_windows.notes NOT LIKE 'From the owner%';

INSERT INTO registration_windows (id, camp_id, session_id, opens_at, closes_at, source_url, verified, notes, updated_at)
SELECT '40f8c11b-012c-5234-a14f-f1783fd6f9ab'::uuid, '7a972e7b-26ad-5421-ad5d-c5afd01b2c47'::uuid, NULL, '2027-02-03T09:00:00-05:00'::timestamptz, NULL::timestamptz, 'https://rwpzoo.ticketapp.org/portal/product/45/events', TRUE, 'From the camp''s site, checked 2026-12-30: "Registration for all Summer ZooCamps begins at 9:00 am on Wednesday, February 3rd at rwpzoo.org."; Year not printed; February 3, 2027 is a Wednesday. Re-read on the camp''s own page by a Claude session on 2026-12-30, not by a person; approved by Andrew by merging this; verified by Bunkcheck on 2026-12-30', now()
WHERE EXISTS (SELECT 1 FROM camps WHERE id = '7a972e7b-26ad-5421-ad5d-c5afd01b2c47'::uuid)
  AND NOT EXISTS (SELECT 1 FROM registration_windows o WHERE o.camp_id = '7a972e7b-26ad-5421-ad5d-c5afd01b2c47'::uuid
      AND o.session_id IS NULL AND o.id <> '40f8c11b-012c-5234-a14f-f1783fd6f9ab'::uuid
      AND o.opens_at >= '2026-07-01T00:00:00+00:00'::timestamptz AND o.opens_at < '2027-09-01T00:00:00+00:00'::timestamptz)
ON CONFLICT (id) DO UPDATE SET opens_at = EXCLUDED.opens_at, closes_at = EXCLUDED.closes_at,
  source_url = EXCLUDED.source_url, verified = EXCLUDED.verified, notes = EXCLUDED.notes, updated_at = now()
  WHERE registration_windows.notes IS NULL OR registration_windows.notes NOT LIKE 'From the owner%';

INSERT INTO registration_windows (id, camp_id, session_id, opens_at, closes_at, source_url, verified, notes, updated_at)
SELECT '006f034f-26db-5641-9527-59a026f9ed3a'::uuid, '3718d393-8a6d-54af-b352-0e69b57e9a5f'::uuid, NULL, '2026-12-08T08:30:00-05:00'::timestamptz, NULL::timestamptz, 'https://lca.edu/mbdc-day/', TRUE, 'From the camp''s site, checked 2026-12-30: "Register for Summer 2027"; date is for new families; Open now. On 7 December the page said ''New families start Tuesday, December 8, 2026 at 8:30 AM.''; that line is gone and the page now has ''Register for Summer 2027'' and a discount for registering by December 14, 2026. Re-read on the camp''s own page by a Claude session on 2026-12-30, not by a person; approved by Andrew by merging this; verified by Bunkcheck on 2026-12-30', now()
WHERE EXISTS (SELECT 1 FROM camps WHERE id = '3718d393-8a6d-54af-b352-0e69b57e9a5f'::uuid)
  AND NOT EXISTS (SELECT 1 FROM registration_windows o WHERE o.camp_id = '3718d393-8a6d-54af-b352-0e69b57e9a5f'::uuid
      AND o.session_id IS NULL AND o.id <> '006f034f-26db-5641-9527-59a026f9ed3a'::uuid
      AND o.opens_at >= '2026-07-01T00:00:00+00:00'::timestamptz AND o.opens_at < '2027-09-01T00:00:00+00:00'::timestamptz)
ON CONFLICT (id) DO UPDATE SET opens_at = EXCLUDED.opens_at, closes_at = EXCLUDED.closes_at,
  source_url = EXCLUDED.source_url, verified = EXCLUDED.verified, notes = EXCLUDED.notes, updated_at = now()
  WHERE registration_windows.notes IS NULL OR registration_windows.notes NOT LIKE 'From the owner%';

INSERT INTO registration_windows (id, camp_id, session_id, opens_at, closes_at, source_url, verified, notes, updated_at)
SELECT '3b712374-38e8-546e-b59f-e56325d501bd'::uuid, '5fa15957-6d96-55f9-99b7-0eb141322920'::uuid, NULL, '2026-12-11T00:00:00-05:00'::timestamptz, NULL::timestamptz, 'https://tdps.tufts.edu/childrens-theater', TRUE, 'From the camp''s site, checked 2026-12-30: "Summer 2027 registration is now open"; day only, no time given; Open now. On 7 December the page said ''Summer 2027 registration will open on Friday, 12/11/2026''. Re-read on the camp''s own page by a Claude session on 2026-12-30, not by a person; approved by Andrew by merging this; verified by Bunkcheck on 2026-12-30', now()
WHERE EXISTS (SELECT 1 FROM camps WHERE id = '5fa15957-6d96-55f9-99b7-0eb141322920'::uuid)
  AND NOT EXISTS (SELECT 1 FROM registration_windows o WHERE o.camp_id = '5fa15957-6d96-55f9-99b7-0eb141322920'::uuid
      AND o.session_id IS NULL AND o.id <> '3b712374-38e8-546e-b59f-e56325d501bd'::uuid
      AND o.opens_at >= '2026-07-01T00:00:00+00:00'::timestamptz AND o.opens_at < '2027-09-01T00:00:00+00:00'::timestamptz)
ON CONFLICT (id) DO UPDATE SET opens_at = EXCLUDED.opens_at, closes_at = EXCLUDED.closes_at,
  source_url = EXCLUDED.source_url, verified = EXCLUDED.verified, notes = EXCLUDED.notes, updated_at = now()
  WHERE registration_windows.notes IS NULL OR registration_windows.notes NOT LIKE 'From the owner%';

INSERT INTO registration_windows (id, camp_id, session_id, opens_at, closes_at, source_url, verified, notes, updated_at)
SELECT '73e5ade8-0ba0-597b-9e22-b45ea4b4b4ea'::uuid, '16c7a0ab-8242-503d-adfc-1ee70ead6338'::uuid, NULL, '2027-02-01T12:00:00-05:00'::timestamptz, NULL::timestamptz, 'https://www.artists-exchange.org/summer-camps', TRUE, 'From the camp''s site, checked 2026-12-30: "Registration Opens February 1, 12pm"; The page said February 2 on 7 December; it now says February 1. Year not printed; February 1, 2027. Re-read on the camp''s own page by a Claude session on 2026-12-30, not by a person; approved by Andrew by merging this; verified by Bunkcheck on 2026-12-30', now()
WHERE EXISTS (SELECT 1 FROM camps WHERE id = '16c7a0ab-8242-503d-adfc-1ee70ead6338'::uuid)
  AND NOT EXISTS (SELECT 1 FROM registration_windows o WHERE o.camp_id = '16c7a0ab-8242-503d-adfc-1ee70ead6338'::uuid
      AND o.session_id IS NULL AND o.id <> '73e5ade8-0ba0-597b-9e22-b45ea4b4b4ea'::uuid
      AND o.opens_at >= '2026-07-01T00:00:00+00:00'::timestamptz AND o.opens_at < '2027-09-01T00:00:00+00:00'::timestamptz)
ON CONFLICT (id) DO UPDATE SET opens_at = EXCLUDED.opens_at, closes_at = EXCLUDED.closes_at,
  source_url = EXCLUDED.source_url, verified = EXCLUDED.verified, notes = EXCLUDED.notes, updated_at = now()
  WHERE registration_windows.notes IS NULL OR registration_windows.notes NOT LIKE 'From the owner%';
