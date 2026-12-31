"""Fill a draft's missing ZIP from the Census geocoder, from the street address on the camp's own page.
Usage: python scripts/drafting/zip_lookup.py DRAFT.json [--city TOWN] [--write]. Writes only on a single match."""
import json, sys, urllib.parse, httpx
p = sys.argv[1]; d = json.load(open(p))
city = sys.argv[sys.argv.index('--city') + 1] if '--city' in sys.argv else d['city']
q = urllib.parse.urlencode({'address': f"{d['street_address']}, {city}, {d['state']}", 'benchmark': 'Public_AR_Current', 'format': 'json'})
url = 'https://geocoding.geo.census.gov/geocoder/locations/onelineaddress?' + q
m = httpx.get(url, timeout=40).json()['result']['addressMatches']
zips = {x['addressComponents']['zip'] for x in m}
print([x['matchedAddress'] for x in m])
if len(zips) != 1: sys.exit('no single ZIP, nothing written')
if '--write' in sys.argv:
    d['zip'] = zips.pop()
    for s in d['sources']: s['fields'] = [f for f in s['fields'] if f != 'zip']
    d['sources'].append({'url': url, 'checked': __import__('datetime').date.today().isoformat(), 'fields': ['zip'], 'note': f"ZIP looked up with the Census geocoder; matched {m[0]['matchedAddress']}"})
    json.dump(d, open(p, 'w'), indent=2, ensure_ascii=False); print('wrote', d['zip'])
