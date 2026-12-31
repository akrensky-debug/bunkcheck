"""Where camps are: the address lookup, one distance used everywhere, and the camp page's map and miles."""

from __future__ import annotations

import pytest

from campfinder.seed import geocode
from campfinder.seed.import_real import build_rows, camp_id, load_dataset
from campfinder.services.geo import camp_point, haversine_miles, miles_to_camp

CAMP = {"slug": "a", "street_address": "1 Main St", "city": "Cranston", "state": "RI", "zip": "02910"}
HIT = '"a","1 Main St, Cranston, RI, 02910","Match","Exact","1 MAIN ST, CRANSTON, RI, 02910","-71.4,41.7","1","L"\n'


def test_a_lookup_counts_only_with_the_camps_own_zip() -> None:
    got = geocode.parse(HIT, {"a": CAMP}, "2026-12-31")["a"]
    assert (got["lat"], got["lng"]) == (41.7, -71.4)
    for text in (HIT.replace("RI, 02910\",\"-", "RI, 02888\",\"-"), '"a","x","No_Match"\n', '"a","x","Tie"\n'):
        assert "lat" not in geocode.parse(text, {"a": CAMP}, "2026-12-31")["a"]


def test_a_new_address_drops_the_old_place() -> None:
    places = geocode.parse(HIT, {"a": CAMP}, "2026-12-31")
    assert geocode.place(CAMP, places) == (41.7, -71.4)
    assert geocode.place({**CAMP, "street_address": "9 Elm St"}, places) == (None, None)
    assert geocode.place({**CAMP, "slug": "b"}, places) == (None, None)


def test_a_camp_with_no_address_sits_at_its_town_and_says_so() -> None:
    assert camp_point({"city": "Cranston", "state": "RI"})[2] is False
    assert camp_point({**CAMP, "lat": 41.7, "lng": -71.4}) == (41.7, -71.4, True)
    assert camp_point({"city": "Atlantis", "state": "RI"}) is None
    assert miles_to_camp(41.8, -71.4, {"city": "Atlantis", "state": "RI"}) is None


def test_the_dataset_is_placed_in_the_right_town() -> None:
    rows = {r["slug"]: r for r in build_rows(load_dataset())[0]}
    placed = [r for r in rows.values() if r["lat"] is not None]
    assert len(placed) >= 800
    # Springfield, PA is several places: this camp was 146 miles from where it is.
    shelly = rows["camp-shelly-ridge-lafayette-hill"]
    assert haversine_miles(shelly["lat"], shelly["lng"], 40.0876, -75.2510) < 3
    assert all(39 < r["lat"] < 48 and -89 < r["lng"] < -66 for r in placed)


def test_the_page_gets_a_map_point_and_miles(client, db) -> None:
    db.tables.setdefault("camps", []).append({
        "id": camp_id("a"), "slug": "a", "name": "Main Street Camp", "camp_type": "day", "verification_status": "unverified",
        "is_active": True, "lat": 41.7, "lng": -71.4, **{k: CAMP[k] for k in ("street_address", "city", "state", "zip")}})
    assert client.get("/api/v1/camps/a").json()["map_point"] == {"lat": 41.7, "lng": -71.4, "exact": True}
    got = client.get("/api/v1/camps/a/distance", params={"town": "providence ri"}).json()
    assert got["from_town"] == "Providence, RI" and got["exact"] is True and 7 < got["miles"] < 10
    assert client.get("/api/v1/camps/a/distance", params={"town": "Atlantis"}).status_code == 404
    assert client.get("/api/v1/camps/nope/distance", params={"town": "Providence, RI"}).status_code == 404


@pytest.mark.asyncio(loop_scope="session")
async def test_moving_a_camp_clears_its_place(migrated) -> None:
    async with migrated.transaction():
        await migrated.execute("INSERT INTO camps (name, street_address, city, state, zip, camp_type, location, lat, lng) "
                               "VALUES ('Mover', '1 Main St', 'Cranston', 'RI', '02910', 'day', 'SRID=4326;POINT(-71.4 41.7)', 41.7, -71.4)")
        await migrated.execute("UPDATE camps SET phone = '1' WHERE name = 'Mover'")
        assert await migrated.fetchval("SELECT lat FROM camps WHERE name = 'Mover'") == 41.7
        await migrated.execute("UPDATE camps SET street_address = '9 Elm St' WHERE name = 'Mover'")
        assert await migrated.fetchval("SELECT lat FROM camps WHERE name = 'Mover'") is None
        await migrated.execute("UPDATE camps SET street_address = '2 Oak St', lat = 41.9, lng = -71.5 WHERE name = 'Mover'")
        assert await migrated.fetchval("SELECT lat FROM camps WHERE name = 'Mover'") == 41.9
        await migrated.execute("DELETE FROM camps WHERE name = 'Mover'")


def test_every_address_has_been_looked_up() -> None:
    places = geocode.load()
    missing = [c["slug"] for _, c in load_dataset()
               if c.get("street_address") and places.get(c["slug"], {}).get("address") != geocode.address_key(c)]
    assert not missing, f"Run `python -m campfinder.seed.geocode` for: {missing[:10]}"
